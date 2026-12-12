# Transferencia completa del proyecto — iPhone → PC Bridge

**Documento:** `TRANSFERENCIA_COMPLETA_DEL_PROYECTO.md`  
**Fecha:** 12 de diciembre de 2026  
**Destinatario:** otro asistente de IA que continuará el desarrollo con el usuario.  
**Naturaleza:** traspaso de conocimiento. **No implementa cambios, no corrige código y no sustituye a una prueba real.**

> **Advertencia de alcance.** Este documento mezcla dos tipos de información:
>
> 1. **Hechos verificables** en el código, Git, configuraciones, scripts y archivos del proyecto.
> 2. **Contexto histórico** procedente del resumen de conversaciones anteriores disponible en esta sesión.
>
> No se han podido consultar las transcripciones completas de todas las conversaciones anteriores. Donde no hay evidencia, se indica expresamente. **No se afirma que algo funcione si no está probado.** Las etiquetas de estado se explican en la sección 1.

---

## Índice

1. [Metodología, fuentes y limitaciones históricas](#1-metodología-fuentes-y-limitaciones-históricas)
2. [Resumen ejecutivo](#2-resumen-ejecutivo)
3. [Historial completo del proyecto](#3-historial-completo-del-proyecto)
4. [Análisis técnico completo](#4-análisis-técnico-completo)
5. [Catálogo de funciones](#5-catálogo-de-funciones)
6. [Diseño e interfaz](#6-diseño-e-interfaz)
7. [Historial de desarrollo](#7-historial-de-desarrollo)
8. [Estado actual real: auditoría](#8-estado-actual-real-auditoría)
9. [Problemas pendientes y limitaciones](#9-problemas-pendientes-y-limitaciones)
10. [Preferencias e instrucciones del usuario](#10-preferencias-e-instrucciones-del-usuario)
11. [Próximos pasos](#11-próximos-pasos)
12. [Reglas de investigación, contradicciones y trazabilidad](#12-reglas-de-investigación-contradicciones-y-trazabilidad)
13. [Apéndices](#13-apéndices)
14. [Confirmación final de la transferencia](#14-confirmación-final-de-la-transferencia)

---

## 1. Metodología, fuentes y limitaciones históricas

### 1.1. Qué se ha revisado

| Fuente | Qué se ha comprobado |
|---|---|
| Resumen serializado de la conversación anterior | Objetivo, decisiones, estado de trabajo, bloqueos y próximos pasos. **No es la transcripción completa.** |
| `git log`, `git status`, `git diff`, `git branch`, `git tag` | 16 commits, una sola rama `main`, sin etiquetas, sin eliminaciones registradas, 4 archivos modificados y 1 nuevo sin commit. |
| Código fuente de `pc/` | `app.py`, `usb_hid.py`, `video_view.py`, `video_receiver.py`, `usb_tunnel.py`, `decoder.py`, `input_bridge.py`, `protocol.py`, `config.py`, `run_pc.py`. |
| Código iOS de `ios/` | `AppMain.swift`, `SampleHandler.swift`, `FrameServer.swift`, `H264Encoder.swift`, `AnnexB.swift`, `project.yml` y ambos `Info.plist`. |
| Firmware ESP32 | `esp32_hid.ino` y su README. |
| Scripts | `build_exe.ps1`, `build_ipa.sh`, `build_firmware.ps1`, `flash_esp32.ps1`, `ci_build_until_success.ps1`. |
| CI | `.github/workflows/ios.yml`, `codemagic.yaml`, `.circleci/config.yml`. |
| Documentación | `README.md`, `docs/SETUP.md`, `docs/PROTOCOL.md`, `GUIA_RAPIDA.txt` del repo y `GUIA_RAPIDA.txt` del Escritorio. |
| Empaquetado | `iPhoneBridge.spec`, `dist\iPhoneBridge.exe`, log del build interrumpido. |
| Entrega | Carpeta `C:\Users\Sebastian\Desktop\iPhoneBridge\`. |
| Entorno | Versiones de Python y librerías instaladas, procesos de build, estructura de carpetas. |

No se han revisado transcripciones completas de conversaciones anteriores porque **no están disponibles en esta sesión**. Tampoco hay una carpeta de tests ni un historial de ejecuciones de CI descargado.

### 1.2. Etiquetas de estado usadas

| Etiqueta | Significado |
|---|---|
| **VERIFICADO** | Hay evidencia directa de que funciona en una prueba real o en un artefacto generado con éxito. |
| **IMPLEMENTADO / NO VERIFICADO** | El código existe y parece completo, pero no se ha probado en condiciones reales. |
| **PARCIAL** | Funciona una parte, o funciona con limitaciones conocidas, o solo se probó de forma puntual. |
| **PENDIENTE** | Está identificado y no implementado. |
| **DESCARTADO** | Se decidió no seguir por esa vía. |
| **BLOQUEADO** | No se puede completar ahora por una dependencia externa o por falta de un artefacto válido. |

### 1.3. Regla de interpretación

- La **presencia de un archivo no demuestra que la función funcione**.
- Un **commit no demuestra una prueba**; solo demuestra que el código se guardó.
- El **historial de Git no es el historial de la conversación**. Git empieza el 11 de diciembre de 2026 con el commit inicial; las ideas y conversaciones anteriores no están en Git.
- Las afirmaciones del resumen histórico se han conservado, pero se han separado de lo comprobado en el proyecto actual.

### 1.4. Correspondencia con las 11 áreas solicitadas

| Área solicitada | Sección de este documento |
|---|---|
| 1. Historial completo | 3 |
| 2. Análisis técnico completo | 4 |
| 3. Todas las funciones | 5 |
| 4. Diseño e interfaz | 6 |
| 5. Historial de desarrollo | 7 |
| 6. Estado actual real | 8 |
| 7. Problemas pendientes | 9 |
| 8. Preferencias e instrucciones | 10 |
| 9. Próximos pasos | 11 |
| 10. Reglas de investigación | 12 |
| 11. Documento final de transferencia | Este documento + sección 14 |

---

## 2. Resumen ejecutivo

**iPhone → PC Bridge** es un proyecto para **ver la pantalla de un iPhone 13 Pro Max en un PC Windows por cable USB** y **controlarlo con el ratón y el teclado del PC, sin jailbreak**.

La arquitectura actual tiene dos mitades:

- **iPhone:** una app SwiftUI con una **Broadcast Upload Extension** de ReplayKit. La extensión captura toda la pantalla, la codifica en **H.264 con VideoToolbox** y la envía por un servidor TCP en el puerto **5000** del dispositivo.
- **PC:** una aplicación **Python + PySide6** que abre un **túnel USB con pymobiledevice3/usbmux**, se conecta al puerto 5000, decodifica con **PyAV** y muestra el vídeo. El ratón y el teclado se convierten en eventos **HID de iOS** mediante los servicios **CoreDevice/IndigoHID** de `pymobiledevice3`, también por USB.

La vía de control original era un **ESP32 que actuaba como teclado y ratón Bluetooth** (HID relativo). Se conserva como **fallback**, pero la vía principal actual es el **control USB absoluto**: el puntero del PC se convierte en un dedo sobre el vídeo, con clic, arrastre, rueda y pulsación larga.

**Estado real, en una frase:** el vídeo por USB está **verificado en vivo**; el control USB absoluto está **implementado pero no verificado en vivo**; el `.exe` que hay en el Escritorio es un build antiguo que **falla al arrancar** por falta de metadatos de `pyimg4`; el rebuild con la corrección quedó **interrumpido** y no se ha validado.

**Objetivo de producto del usuario:** un único `.exe` sencillo, servicios gratuitos, sin jailbreak, control por USB, y que las acciones del lado del iPhone las haga el asistente (el usuario no es técnico).

---

## 3. Historial completo del proyecto

> **Nota de honestidad histórica.** Las conversaciones completas anteriores a esta sesión no están disponibles. Lo que sigue se ha reconstruido con el resumen histórico disponible, el contenido del repositorio, los mensajes de Git, la documentación y los artefactos de entrega. Cuando un detalle no se puede confirmar, se dice. No se inventan fechas, frases literales ni pruebas.

### 3.1. La idea original

El usuario quería **usar el iPhone desde el PC**: ver su pantalla en una ventana de Windows y manejarlo con el **ratón y el teclado del ordenador**, con la sensación de un escritorio remoto, pero **por cable USB** y **sin jailbreak**.

Restricciones y preferencias que aparecen de forma consistente:

- PC con **Windows 10/11**.
- **iPhone 13 Pro Max**, en la documentación aparece **iOS 27**.
- **Sin jailbreak**.
- **Cable USB**, no dependencia de Wi-Fi.
- **Baja latencia**.
- **Un solo `.exe`** para el usuario final, sin instalar Python ni dependencias.
- **Servicios gratuitos** siempre que sea posible; el usuario ya dispone de un **certificado de pago de GBox** para firmar el IPA.
- El usuario **no es técnico**: prefiere que el asistente haga las operaciones del iPhone y que las instrucciones sean simples.
- El objetivo estético/funcional es que el ratón del PC se comporte como un **puntero real sobre la pantalla del iPhone**, no como un cursor relativo que hay que “capturar”.

### 3.2. Primera arquitectura: ESP32 como teclado y ratón Bluetooth

La primera versión del repositorio (commit `c12b8ca`, 11 de diciembre de 2026) ya incluía:

- La app iOS con ReplayKit y VideoToolbox.
- El receptor de PC con PySide6 y PyAV.
- El **firmware ESP32** `firmware/esp32_hid/esp32_hid.ino`.
- El módulo `pc/input_bridge.py` para hablar con el ESP32 por puerto serie.
- La guía `GUIA_RAPIDA.txt` y la documentación `docs/SETUP.md`.

**Por qué se eligió el ESP32:** sin jailbreak, iOS no permite inyectar eventos HID globales por software. La forma “limpia” de tener un cursor y un teclado reales era emular un **teclado/ratón Bluetooth HID** que iOS acepta de forma nativa mediante **AssistiveTouch**. El PC enviaba por USB serial mensajes JSON al ESP32 y este los convertía en informes BLE.

**Qué se construyó:**

- Firmware con `ESP32-BLE-Combo` y `ArduinoJson`, nombre BLE **“iPhone Bridge”**, LED de estado.
- Protocolo JSON por líneas: `{"t":"m","dx":..,"dy":..}` para mover, `{"t":"b","b":..}` para botones, `{"t":"c","b":..}` para clic, `{"t":"s","d":..}` para rueda, `{"t":"k","txt":".."}` para texto y `{"t":"key","k":".."}` para teclas especiales.
- `pc/input_bridge.py` con autodetección de puertos ESP32 (`esp32`, `cp210`, `ch340`, etc.).
- Scripts `build_firmware.ps1` (arduino-cli, core ESP32 2.0.17) y `flash_esp32.ps1` (esptool), para no depender del Arduino IDE.
- Guía de emparejamiento en AssistiveTouch → Dispositivos Bluetooth.

**Problemas de esta vía:**

- Requiere hardware adicional y emparejamiento Bluetooth.
- El ratón es **relativo**: hay que capturar el cursor del PC, recentrarlo y moverlo con sensibilidad. No se comporta como un puntero absoluto sobre el vídeo.
- El modo de control se activaba con **F8** y ocultaba el cursor del PC.
- La experiencia no era la de un “escritorio remoto” que el usuario quería.
- El texto por BLE es ASCII; acentos y emoji pueden fallar.

### 3.3. Cambio de opinión: control USB absoluto con CoreDevice/IndigoHID

La idea nueva fue usar los **servicios de desarrollo de Apple** que `pymobiledevice3` expone por USB, en concreto:

- `UserspaceRsdTunnel` para abrir el canal de desarrollo (RSD).
- `IndigoHIDService` para enviar eventos de **digitizer** (toque absoluto) al iPhone.
- `touch_session` + `create_keyboard_service` + `send_keyboard` para el teclado.
- `mobile_image_mounter.auto_mount` para montar la **imagen de desarrollador (DDI)** si hace falta.

Con esto, el puntero del PC puede convertirse en un **dedo absoluto** sobre el vídeo:

- Mover el ratón mueve un puntero visual.
- Clic izquierdo = tocar; mantener y arrastrar = deslizar.
- Rueda = gesto de desplazamiento.
- Clic derecho = **pulsación larga** (iOS no tiene clic derecho).
- Teclado del PC = texto en el iPhone.

El **ESP32 se degradó a fallback**. El modo relativo con F8 se conserva solo para ese fallback. La documentación del repositorio, en cambio, no se actualizó del todo: sigue describiendo el ESP32 como vía principal en varios sitios.

Se usó un **tap HID** en coordenadas normalizadas `(0.5, 0.356)` para iniciar la transmisión desde la pantalla del iPhone. Eso es evidencia puntual de que la inyección de toque puede funcionar; **no** demuestra que la integración completa de la ventana (arrastre, rueda, clic derecho, teclado) esté verificada.

### 3.4. La vía de vídeo

La vía que se consolidó y se probó en vivo es:

1. La **Broadcast Upload Extension** captura toda la pantalla mediante ReplayKit.
2. `H264Encoder` configura `VTCompressionSession` en tiempo real, sin reordenación de frames (sin B-frames), perfil **H.264 Main**, keyframe cada ~1 segundo, 60 fps objetivo y **12 Mbps**.
3. `AnnexB.swift` convierte los NAL de VideoToolbox (AVCC) a **Annex-B** y reinyecta **SPS/PPS** antes de cada keyframe para que el PC pueda engancharse en cualquier momento.
4. `FrameServer` abre un `NWListener` TCP en el puerto **5000** del iPhone y envía mensajes `[type u8][length u32 BE][payload]`.
5. En el PC, `UsbTunnel` ejecuta un **forwarder usbmux dentro del proceso** para que `127.0.0.1:5000` llegue al puerto 5000 del iPhone por el cable.
6. `VideoReceiver` se conecta como cliente, lee los mensajes, decodifica con **PyAV** y emite `QImage` a la ventana.

**Resultado histórico registrado:** el espejo se verificó en vivo, con aproximadamente **30 fps** y frames reales (se menciona TikTok como prueba visual). `probe_stream.py` leyó H.264 correctamente. Ese script de prueba **no está en el repositorio actual**; era un artefacto temporal.

### 3.5. Empaquetado y distribución

- El usuario quería un **único `.exe`**. Se eligió **PyInstaller `--onefile --windowed`**.
- Para que el túnel funcione dentro del `.exe`, se implementó el forwarder **en proceso**, con un fallback a la CLI `pymobiledevice3 usbmux forward`.
- Se excluyeron módulos pesados de Qt (WebEngine, Pdf, Quick, Qml, Multimedia, 3D) y otros (tkinter, IPython, fastapi, uvicorn, matplotlib) para reducir tamaño.
- Se añadieron `--collect-all` para `pymobiledevice3`, `pmd_pytcp`, `pmd_net_addr`, `pmd_net_proto` y `av`.
- El `.exe` resultante pesa **127.219.397 bytes** y tarda unos **15 segundos** en arrancar (onefile).
- El build del 12/12 a las 15:19 **no incluye** `--copy-metadata pyimg4` y **falla** con `No package metadata was found for pyimg4`.
- Se añadió `--copy-metadata pyimg4` al script y se hizo **lazy** la importación de `UsbHid` en `app.py` para que un fallo de control no impida abrir la ventana/vídeo.
- El rebuild con la corrección **se interrumpió** (se detuvo el proceso de PyInstaller) y **no hay un `.exe` válido con la corrección**.

### 3.6. La app iOS y la firma

- El proyecto iOS se genera con **XcodeGen** (`ios/project.yml`) y se compila con `xcodebuild` **sin firma** (`CODE_SIGNING_ALLOWED=NO`).
- El usuario no tiene Mac. Se usaron tres vías de CI gratuitas:
  - **GitHub Actions** (`macos-26`, Xcode 27, selección del Xcode más nuevo).
  - **Codemagic** (`mac_mini_m2`, Xcode latest).
  - **CircleCI** (`xcode: 27.3.0`, `m4pro.medium`).
- El IPA sin firmar se firma e instala con **GBox** (certificado de pago) o, alternativamente, con **Sideloadly** y Apple ID gratis (caduca a los 7 días).
- El IPA de entrega existe en el Escritorio: `iPhoneBridge-unsigned.ipa`, **42.588 bytes**, del 11/12 a las 13:50.
- Los runners macOS gratuitos han tenido **sequías de capacidad**; por eso se creó `ci_build_until_success.ps1`, que mantiene hasta **5 builds en cola** y descarga el artefacto cuando alguno termina.

### 3.7. Solicitudes, decisiones y cambios de opinión

> La atribución exacta (“lo pidió el usuario” vs “lo propuso el asistente”) no está disponible en las transcripciones. La tabla distingue **requisitos del usuario** (constan como objetivos) de **decisiones técnicas** (constan como soluciones adoptadas). No se atribuye una idea a una persona si no hay evidencia.

| Tema | Requisito del usuario | Decisión técnica adoptada | Estado |
|---|---|---|---|
| Ver la pantalla en el PC | Sí, objetivo central | ReplayKit + VideoToolbox + TCP + PyAV | Verificado en vivo |
| Controlar con ratón/teclado | Sí, objetivo central | HID por USB (IndigoHID) y fallback ESP32 | Control USB no verificado |
| Sin jailbreak | Sí, restricción | Servicios de desarrollo de Apple + ReplayKit | Respetado |
| Por USB | Sí, preferencia fuerte | usbmux + forwarder en proceso | Verificado para vídeo |
| Un solo `.exe` | Sí | PyInstaller onefile | Bloqueado por el crash de `pyimg4` |
| Gratuito | Sí | CI gratuitos, GBox ya pagado | Usado |
| Ratón absoluto tipo escritorio remoto | Sí, preferencia de UX | IndigoHID con coordenadas 0..1 y puntero visual | Implementado, no verificado |
| Evitar hardware extra | Surgió al simplificar | ESP32 sigue disponible, pero no es necesario | Implementado |
| Empezar la transmisión desde el PC | Aparece como comodidad | Tap HID puntual `(0.5, 0.356)`; **no** está integrado en la UI | Parcial / manual |
| Audio del sistema | Roadmap | No implementado | Pendiente |
| HEVC/H.265 | Roadmap | No implementado | Pendiente |
| Sensibilidad y aceleración en la UI | Roadmap | Solo `config.json`; no hay panel | Pendiente |

### 3.8. Funciones y caminos descartados

| Camino | Por qué se descartó |
|---|---|
| **Jailbreak** | El usuario no lo quiere; además rompe la simplicidad y la seguridad. |
| **Wi-Fi como transporte principal** | Se eligió USB por latencia y estabilidad; el túnel usbmux es USB. |
| **ESP32 como control principal** | La experiencia relativa no era la deseada; se conserva como fallback. |
| **Ratón relativo como modo por defecto** | El modo absoluto es más natural; F8 queda solo para el fallback. |
| **Compilar el IPA con GBox** | GBox no compila; solo firma e instala. El build necesita macOS/CI. |
| **Runners de CI de pago** | La cuenta daba errores de facturación; se usan los gratuitos. |
| **Inyectar HID “global” por software sin jailbreak** | No es posible con APIs públicas; la vía CoreDevice es un servicio de desarrollo, no una inyección global arbitraria. |

### 3.9. Lo que todavía no se ha conseguido

- Un `.exe` final que arranque sin el error de `pyimg4`.
- Probar en vivo el control USB completo desde la ventana.
- Confirmar que el teclado (`touch_session`) convive con la transmisión de pantalla activa.
- Actualizar toda la documentación para que describa el control USB como vía principal.
- Guardar en Git el trabajo de control USB (ahora mismo está sin commit).
- Revocar el token de CircleCI usado durante la configuración.
- Medir latencia real de forma rigurosa y decidir si hace falta optimizar.

---

## 4. Análisis técnico completo

### 4.1. Ficha básica

| Campo | Valor |
|---|---|
| Nombre del proyecto | **iPhone → PC Bridge** (también “iPhone PC Bridge”). |
| Nombre del ejecutable | `iPhoneBridge.exe`. |
| Nombre de la app iOS | **iPhone Bridge** (`CFBundleDisplayName`). |
| Bundle ID de la app | `com.example.iphonebridge`. |
| Bundle ID de la extensión | `com.example.iphonebridge.broadcast`. |
| Repositorio Git | `sebastienclerjeune-a11/iphone-bridge` (según `ci_build_until_success.ps1`). |
| Raíz local | `C:\Users\Sebastian\Documents\Default Project\iphone-bridge\`. |
| Plataforma del PC | Windows 10/11 (entorno actual: Windows 10.0.19045). |
| Plataforma del iPhone | iOS 16+; dispositivo documentado: iPhone 13 Pro Max con iOS 27. |
| Licencia | No hay archivo `LICENSE` en el repositorio. |
| Base de datos | No hay. La configuración es un JSON local. |
| Servicios en la nube | Solo CI para compilar el IPA (GitHub Actions / Codemagic / CircleCI). La app en sí no usa nube. |

### 4.2. Tecnologías y dependencias

#### iPhone

| Tecnología | Uso |
|---|---|
| **Swift 5 / SwiftUI** | Interfaz de la app contenedora. |
| **ReplayKit** | `RPBroadcastSampleHandler` y `RPSystemBroadcastPickerView`. |
| **VideoToolbox** | Codificación H.264 por hardware (`VTCompressionSession`). |
| **CoreMedia / CoreVideo** | `CMSampleBuffer`, `CVPixelBuffer`, tiempos de presentación. |
| **Network.framework** | `NWListener` y `NWConnection` para el servidor TCP. |
| **XcodeGen** | Genera `iPhoneBridge.xcodeproj` desde `project.yml`. |
| **xcodebuild** | Compilación sin firma en macOS/CI. |

#### PC

| Tecnología | Versión observada | Uso |
|---|---|---|
| **Python** | 3.15.2 | Lenguaje del cliente. |
| **PySide6** | 6.12.1 | Interfaz Qt (ventana, botones, pintura). |
| **PyAV (`av`)** | 19.0.2 | Decodificación H.264 con FFmpeg. |
| **NumPy** | 2.5.5 | Arrays de frames BGRA. |
| **pymobiledevice3** | 11.75.0 | usbmux, túnel RSD, IndigoHID, montaje DDI. |
| **pyserial** | 3.5 | Fallback ESP32 por puerto serie. |
| **PyInstaller** | 6.22.3 | Empaquetado onefile. |
| **pyimg4** | 0.8.9 | Dependencia transitiva de `pymobiledevice3`; origen del crash de metadatos. |
| **pmd-pytcp / pmd-net-*** | 0.3.9 / 0.0.3 | Pila TCP de usuario usada por el túnel. |

`pc/requirements.txt` declara `PySide6>=6.6`, `av>=12.0`, `numpy>=1.24`, `pymobiledevice3>=4.0` y `pyserial>=3.5`. **No** incluye PyInstaller (lo instala el script de build) ni esptool (lo instala el script de flasheo).

### 4.3. Arquitectura

```
┌──────────────────────────── iPhone 13 Pro Max ────────────────────────────┐
│                                                                           │
│  App SwiftUI "iPhone Bridge"                                              │
│    └── RPSystemBroadcastPickerView  (elige la extensión)                  │
│                                                                           │
│  Broadcast Upload Extension                                               │
│    ├── SampleHandler: recibe CMSampleBuffers de ReplayKit                 │
│    ├── H264Encoder: VideoToolbox, H.264 Main, 60 fps, 12 Mbps             │
│    ├── AnnexB: AVCC → Annex-B + SPS/PPS antes de cada keyframe            │
│    └── FrameServer: NWListener TCP :5000                                  │
│          mensajes [type u8][length u32 BE][payload]                       │
│            0x01 = vídeo H.264 Annex-B                                     │
│            0x02 = JSON de configuración {"magic":"ISB1",...}              │
└───────────────────────────────────┬───────────────────────────────────────┘
                                    │ cable USB
                                    │ usbmuxd (servicio de Apple)
┌───────────────────────────────────▼───────────────────────────────────────┐
│ PC Windows                                                                │
│                                                                           │
│  iPhoneBridge.exe (PyInstaller onefile)                                   │
│    ├── UsbTunnel (hilo + asyncio)                                         │
│    │     UsbmuxTcpForwarder: 127.0.0.1:5000 → iPhone:5000                 │
│    │     fallback: CLI `pymobiledevice3 usbmux forward`                   │
│    ├── VideoReceiver (hilo)                                               │
│    │     socket → protocolo → H264Decoder (PyAV) → QImage                 │
│    ├── VideoView (Qt)                                                     │
│    │     pinta el frame, mapea ratón/teclado, dibuja el puntero           │
│    ├── UsbHid (hilo + asyncio propio)                                     │
│    │     UserspaceRsdTunnel → DDI → IndigoHIDService                      │
│    │     touch_session → keyboard service                                 │
│    └── Esp32Input (fallback opcional, serial)                             │
└───────────────────────────────────────────────────────────────────────────┘
```

**Dos túneles distintos, misma filosofía USB:**

- **Vídeo:** `usbmux` reenvía un puerto TCP. Es un túnel de red sobre USB.
- **Control:** `UserspaceRsdTunnel` abre el canal de desarrollo (RSD) y habla con servicios CoreDevice. No usa el puerto 5000.

### 4.4. Estructura de carpetas y archivos

```
iphone-bridge/
├── .circleci/config.yml              # CI CircleCI (macOS M4 Pro)
├── .github/workflows/ios.yml         # CI GitHub Actions (macOS)
├── .gitattributes
├── .gitignore
├── codemagic.yaml                    # CI Codemagic (macOS M2)
├── GUIA_RAPIDA.txt                   # Guía del repo (desactualizada: ESP32/F8)
├── iPhoneBridge.spec                 # Spec generada por PyInstaller (gitignored)
├── README.md                         # Visión general (parcialmente desactualizada)
├── run_pc.py                         # Punto de entrada; incluye --selftest
├── docs/
│   ├── PROTOCOL.md                   # Protocolo de vídeo
│   └── SETUP.md                      # Puesta en marcha (parcialmente desactualizada)
├── firmware/
│   └── esp32_hid/
│       ├── esp32_hid.ino             # Firmware BLE HID
│       └── README.md                 # Instrucciones del ESP32
├── ios/
│   ├── project.yml                   # XcodeGen
│   ├── App/
│   │   ├── AppMain.swift             # UI SwiftUI + picker
│   │   └── Info.plist
│   └── BroadcastExtension/
│       ├── SampleHandler.swift       # Entrada de ReplayKit
│       ├── H264Encoder.swift         # VideoToolbox
│       ├── AnnexB.swift              # Conversión a Annex-B
│       ├── FrameServer.swift         # Servidor TCP
│       └── Info.plist
├── pc/
│   ├── __init__.py
│   ├── __main__.py                   # python -m pc
│   ├── main.py                       # python -m pc.main
│   ├── app.py                        # Ventana principal
│   ├── config.py                     # Dataclass de configuración
│   ├── config.example.json
│   ├── protocol.py                   # Cabecera del protocolo
│   ├── decoder.py                    # H264Decoder (PyAV)
│   ├── usb_tunnel.py                 # Forwarder usbmux en proceso
│   ├── video_receiver.py             # Cliente TCP + decode + señales Qt
│   ├── video_view.py                 # Widget de vídeo e input
│   ├── usb_hid.py                    # Control USB CoreDevice/IndigoHID
│   ├── input_bridge.py               # Fallback ESP32 por serial
│   └── requirements.txt
└── scripts/
    ├── build_exe.ps1                 # PyInstaller
    ├── build_ipa.sh                  # xcodebuild sin firma
    ├── build_firmware.ps1            # arduino-cli
    ├── flash_esp32.ps1               # esptool
    └── ci_build_until_success.ps1    # Reintentos de CI y descarga del IPA
```

Archivos ignorados por Git que existen en local: `.venv/`, `build/`, `dist/`, `iPhoneBridge.spec`, `config.json` (si se crea), `iPhoneBridge_error.log`, `out/`.

### 4.5. Módulos de la PC, uno por uno

#### `run_pc.py`

- Punto de entrada del `.exe`.
- Si recibe `--selftest`, importa `pymobiledevice3.usbmux`, `UsbmuxTcpForwarder`, `H264Decoder` y `UsbTunnel`, escribe `selftest.txt` junto al ejecutable y sale. Sirve para comprobar que las partes dinámicas funcionan dentro del binario congelado.
- En uso normal llama a `pc.app.run()`.

#### `pc/app.py`

- Ventana `QMainWindow` de **520×920**.
- Contiene `VideoView`, cinco botones (`Iniciar todo`, `Túnel USB`, `Vídeo`, `Control USB`, `Reconectar control`), una etiqueta de estado y una etiqueta de control USB.
- Crea `UsbTunnel`, `VideoReceiver` y, de forma **lazy**, `UsbHid` (importado dentro de `connect_usb` para que un fallo de `pymobiledevice3` no impida abrir la app).
- Conecta señales: `frame_ready → view.set_frame`, `status_changed → status.setText`, `control_changed → on_control_changed`, `usb_status/usb_ready → etiquetas`.
- `F8` es un `QShortcut` global de la ventana, pero `toggle_relative_control()` **solo actúa si el modo es relativo**.
- `closeEvent` detiene receiver, túnel, USB HID y ESP32.
- `run()` captura excepciones de arranque, escribe `iPhoneBridge_error.log` y muestra un `QMessageBox` (pensado para el `.exe` sin consola).

#### `pc/config.py`

Dataclass `Config` con:

| Campo | Valor por defecto | Función |
|---|---|---|
| `device_video_port` | `5000` | Puerto dentro del iPhone. |
| `local_video_port` | `5000` | Puerto local del PC. |
| `host` | `127.0.0.1` | Interfaz local. |
| `device_serial` | `None` | UDID; `None` = primer iPhone. |
| `require_usb` | `True` | Ignorar dispositivos Wi-Fi. |
| `tunnel_command` | `["pymobiledevice3","usbmux","forward","{local}","{device}"]` | Fallback CLI. |
| `esp32_port` | `None` | Puerto serie; `None` = autodetectar. |
| `esp32_baud` | `115200` | Velocidad serie. |
| `mouse_sensitivity` | `1.0` | Sensibilidad relativa. |
| `scroll_step` | `1` | Paso de rueda (legacy). |
| `max_display_width` | `900` | Downscale de vídeo; `0` = nativo. |

`Config.load("config.json")` lee el JSON **desde el directorio de trabajo actual**, no desde la carpeta del `.exe`. Si no existe, usa los valores por defecto. `save()` escribe el JSON.

#### `pc/protocol.py`

- `TYPE_VIDEO = 0x01`, `TYPE_CONFIG = 0x02`.
- `HEADER = struct.Struct(">BI")`: 1 byte de tipo + 4 bytes de longitud big-endian.
- `MAX_PAYLOAD = 16 MiB` como protección.
- `MAGIC = "ISB1"`.

#### `pc/decoder.py`

- `H264Decoder(max_width=900)` crea un `av.CodecContext` H.264 en modo lectura.
- `decode(data)` parsea Annex-B, decodifica paquetes y devuelve arrays NumPy BGRA.
- Si un paquete está corrupto (por ejemplo, el cliente se engancha a mitad de stream), lo ignora y espera al siguiente keyframe.
- El downscale se hace en el decoder para reducir el coste de copia por frame.

#### `pc/usb_tunnel.py`

- `UsbTunnel.start()` lanza un hilo con su propio event loop.
- En el hilo, `usbmux.list_devices()` comprueba que hay un iPhone.
- Crea `UsbmuxTcpForwarder(serial, device_video_port, local_video_port, listening_event, usbmux_connection_type="USB")` y lo arranca en `host`.
- Espera hasta 8 s a que el puerto esté listo; si falla, lanza un error legible.
- Si la librería no está disponible, usa el comando de `tunnel_command` como subproceso y espera a que el puerto abra.
- `stop()` detiene el forwarder y el subproceso.
- `_friendly()` traduce errores de conexión a mensajes para el usuario.

**Limitación importante:** la pila `pmd_pytcp` es **global al proceso**. Solo debe existir **un túnel de este tipo** a la vez; hay que cerrarlo con `aclose()` para liberar la pila. No se ha probado con varios túneles simultáneos.

#### `pc/video_receiver.py`

- `VideoReceiver` es un `QObject` con señales `frame_ready(QImage)`, `status_changed(str)` y `config_received(dict)`.
- Hilo `video-receiver`: crea un `H264Decoder`, conecta a `host:port` con timeout de 2 s, lee mensajes, decodifica y emite frames.
- Emite estados: “Esperando transmisión en el iPhone…”, “Conectado. Esperando vídeo…”, “Vídeo WxH (h264)”, **“Vídeo en directo”** en el primer frame.
- Timeout de socket de 5 s; tras ~20 s de silencio (4 timeouts) considera el stream muerto y reconecta.
- **Backoff:** 0,25 s si hubo datos; **2 s si no hubo datos**. Esto evita miles de reconexiones por segundo y el agotamiento de puertos efímeros de Windows.
- Crea un decoder nuevo tras cada reconexión.

#### `pc/video_view.py`

- Widget de vídeo con fondo `#0b0b0f`.
- Mantiene el aspect ratio con `KeepAspectRatio` y calcula el rectángulo de la imagen.
- **Modo absoluto (USB):** el cursor del PC sigue visible; se dibuja un anillo blanco de 2 px con relleno negro translúcido (radio 9) en la posición normalizada.
- **Modo relativo (ESP32):** oculta el cursor, hace `grabMouse`/`grabKeyboard`, recentra el cursor y mueve con sensibilidad; F8 entra/sale.
- Ratón absoluto:
  - Movimiento → `touch_move` solo si se está arrastrando.
  - Clic izquierdo → `touch_down`; soltar → `touch_up`.
  - Clic derecho → `press(x, y, 0.7)` (pulsación larga).
  - Rueda → `scroll(x, y, ±1)`, que se traduce en un swipe vertical de 0,16 s y 0,32 de recorrido.
- Teclado: teclas especiales (`ENTER`, `BACKSPACE`, `TAB`, `ESC`, flechas, `DELETE`, `SPACE`) y texto imprimible.
- Protección contra doble F8: ignora repeticiones en menos de 250 ms.
- Si se arrastra fuera de la imagen, mantiene el dedo en el borde.

#### `pc/usb_hid.py` (nuevo, sin commit)

- `UsbHid` replica la API del `Esp32Input`, pero con `absolute = True`.
- Hilo propio `usb-hid` con event loop propio; la UI nunca se bloquea.
- Cola `_CommandQueue` thread-safe; los movimientos repetidos se **fusionan** (`merge=True`) para no acumular latencia.
- Conexión:
  1. `list_devices()`; si no hay iPhone, error “el iPhone no está conectado por USB”.
  2. `UserspaceRsdTunnel(serial).aopen()`.
  3. `IndigoHIDService(rsd).__aenter__()`.
  4. Si falla, asume DDI no montada: `auto_mount(rsd)` y reintenta.
  5. Marca `ready` y avisa a la UI.
- Toque: `send_digitizer(x, y, START/POSITION/END)` con coordenadas 0..1.
- Pulsación: `IndigoHIDService.tap(x, y, hold=...)`.
- Arrastre: `IndigoHIDService.drag(x1, y1, x2, y2, steps=10, duration=...)`.
- Teclado **lazy**: en la primera tecla abre `touch_session(rsd, display_id=1)`, crea el servicio de teclado y envía usos HID con `send_keyboard`. Si falla, marca `_kb_failed` y **no tumba el control del ratón**.
- `_plain()` normaliza acentos: `ñ→n`, `ü→u`, `¿→?`, `¡→!`, `º→o`, `ª→a`, `€→EUR`, y elimina diacríticos combinados.
- Reintenta la conexión con backoff 0,5 s → 5 s.
- `close()` envía `__close__`, espera 5 s al hilo y hace teardown.

#### `pc/input_bridge.py` (fallback)

- `Esp32Input` abre el puerto serie (autodetecta ESP32/CP210/CH340/CH910/Silicon Labs; si no, primer puerto).
- Envía JSON por líneas: `m` (mover), `b` (botones), `c` (clic), `s` (rueda), `k` (texto), `key` (tecla especial).
- `connected` comprueba que el puerto está abierto.

#### `pc/decoder.py` y `pc/protocol.py`

Ya descritos; son las piezas compartidas entre receptor y decodificador.

### 4.6. Módulos iOS, uno por uno

#### `ios/project.yml`

- Nombre `iPhoneBridge`, bundle prefix `com.example.iphonebridge`, deployment target **iOS 16.0**, Swift 5.0.
- Target app `iPhoneBridge` (solo iPhone, sin Catalyst), con dependencia embebida de `BroadcastExtension`.
- Target extensión `BroadcastExtension`, tipo `app-extension`, bundle `com.example.iphonebridge.broadcast`.
- `GENERATE_INFOPLIST_FILE: NO`; usa los plist del proyecto.

#### `ios/App/AppMain.swift`

- `@main struct iPhoneBridgeApp` con `WindowGroup`.
- `ContentView` con `NavigationStack` + `ScrollView`.
- Título “iPhone → PC Bridge”, subtítulo que **todavía menciona ESP32 HID**, botón redondo de 84×84 (`BroadcastPickerButton`), instrucciones numeradas de 4 pasos (los pasos 2 y 4 todavía hablan de túnel/receptor y F8).
- `BroadcastPickerButton` es un `UIViewRepresentable` sobre `RPSystemBroadcastPickerView`; fija `preferredExtension = "<bundleID>.broadcast"` y oculta el botón de micrófono.

#### `ios/BroadcastExtension/SampleHandler.swift`

- `RPBroadcastSampleHandler`.
- Al empezar: `server.start(port: 5000)`.
- Al terminar: `encoder.finish()`, `encoder = nil`, `server.stop()`.
- En cada sample de vídeo:
  - Obtiene el `CVPixelBuffer`.
  - En el primer frame crea `H264Encoder(width, height, fps: 60, bitrate: 12_000_000)`.
  - Envía la config JSON `{"magic":"ISB1","codec":"h264","width":W,"height":H}`.
  - Codifica con el PTS del sample.
- Ignora audio y otros tipos de sample.

#### `ios/BroadcastExtension/H264Encoder.swift`

- `VTCompressionSessionCreate` con H.264.
- `RealTime = true`, `AllowFrameReordering = false` (sin B-frames), `ProfileLevel = H264_Main_AutoLevel`.
- `AverageBitRate = 12 Mbps`, `MaxKeyFrameInterval = fps`, `MaxKeyFrameIntervalDuration = 1 s`, `ExpectedFrameRate = fps`, `PrioritizeEncodingSpeedOverQuality = true`.
- `encode(pixelBuffer:pts:)`, `finish()` y callback que entrega `CMSampleBuffer`.

#### `ios/BroadcastExtension/AnnexB.swift`

- Convierte los NAL con longitud (AVCC) a Annex-B (`00 00 00 01`).
- Reinyecta SPS/PPS antes de cada keyframe.
- Permite que el PC se enganche a mitad de stream o se reconecte sin reiniciar la extensión.

#### `ios/BroadcastExtension/FrameServer.swift`

- `NWListener` TCP con `allowLocalEndpointReuse = true`.
- Guarda conexiones en un diccionario protegido por `NSLock`.
- `sendConfig(json:)` y `sendVideo(_:)` construyen `[type][length BE][payload]`.
- `send` envía a **todas** las conexiones (soporta varios clientes).
- `stop()` cancela conexiones y listener.
- Si el listener falla, no mata la extensión; el PC reintenta.

#### `Info.plist`

- App: `CFBundleDisplayName = iPhone Bridge`, `CFBundleShortVersionString = 1.0`, `CFBundleVersion = 1`, requiere arm64, orientaciones vertical/horizontal.
- Extensión: `NSExtensionPointIdentifier = com.apple.broadcast-services-upload`, clase principal `$(PRODUCT_MODULE_NAME).SampleHandler`, modo `RPBroadcastProcessModeSampleBuffer`.

### 4.7. Protocolo de vídeo

```
┌──────────┬───────────────────┬─────────────────┐
│ type u8  │ length u32 (BE)   │ payload         │
└──────────┴───────────────────┴─────────────────┘
```

| Tipo | Contenido |
|---:|---|
| `0x01` | Access unit H.264 en Annex-B (`00 00 00 01` + NAL…). |
| `0x02` | JSON UTF-8: `{"magic":"ISB1","codec":"h264","width":1170,"height":2532}`. |

Detalles:

- La config se envía **cuando se crea el encoder**, no necesariamente al conectar un cliente nuevo. Si el PC se conecta después del primer frame, puede no recibir la config, pero el vídeo sigue siendo decodificable porque los SPS/PPS van delante de cada keyframe.
- `FrameServer` envía a todos los clientes; no hay autenticación ni cifrado en el socket (va por USB).
- El puerto es **5000** en el dispositivo y **5000** en local por defecto.

### 4.8. Flujos internos

#### Arranque típico

1. Usuario conecta el iPhone por USB, lo desbloquea y acepta “Confiar en este equipo”.
2. Abre `iPhoneBridge.exe` (o `python -m pc.main`).
3. Pulsa **Iniciar todo**:
   - `UsbTunnel.start()` abre `127.0.0.1:5000`.
   - `VideoReceiver.start()` intenta conectar.
   - `connect_usb()` crea `UsbHid` y lo arranca.
4. En el iPhone, abre la app y pulsa el botón de transmisión; elige `BroadcastExtension` y “Iniciar transmisión”.
5. El vídeo aparece; el estado cambia a “Vídeo en directo”.
6. El usuario mueve el ratón sobre el vídeo y controla el iPhone.

#### Flujo de control absoluto

```
mouseMoveEvent → _normalized → touch_move (si dragging) → cola → asyncio → IndigoHID.send_digitizer(POSITION)
mousePress izquierdo → touch_down → START
mouseRelease izquierdo → touch_up → END
mousePress derecho → press(hold=0.7) → IndigoHID.tap
wheelEvent → scroll → swipe vertical 0.16 s
keyPressEvent → type_text / special_key → cola → teclado HID
```

#### Flujo de reconexión

- **Vídeo:** si el socket se cierra o pasan ~20 s sin datos, cierra, crea decoder nuevo y reintenta con backoff 0,25 s / 2 s.
- **Control:** si un comando de ratón falla, `_reconnect()` hace teardown y `_connect_forever()`. Si falla una tecla, solo cierra el teclado y marca `_kb_failed`; el ratón sigue.
- **DDI:** si `IndigoHIDService` no abre, intenta `auto_mount` y reintenta una vez.

#### Cierre

- `closeEvent` detiene receiver, túnel, USB HID y ESP32.
- `UsbHid.close()` envía `__close__`, espera 5 s y hace teardown.
- `UsbTunnel.stop()` detiene el forwarder y el subproceso.

### 4.9. Configuración, persistencia y logs

- **Configuración:** `config.json` en el directorio de trabajo; si no existe, valores por defecto. `pc/config.example.json` es la plantilla.
- **No hay base de datos.**
- **No hay telemetría ni nube.**
- **Log de arranque:** `iPhoneBridge_error.log` junto al ejecutable (o en `.` si no está congelado), con el traceback.
- **Selftest:** `selftest.txt` junto al ejecutable.
- **Estado en memoria:** última posición del puntero, botón pulsado, cola de comandos, conexiones TCP.

### 4.10. Integraciones externas

| Integración | Uso | Dependencia |
|---|---|---|
| **usbmuxd / Apple Mobile Device** | Detectar el iPhone y reenviar puertos. | iTunes o “Apple Devices” instalado; iPhone confiado. |
| **pymobiledevice3** | Túnel de vídeo, RSD, DDI, IndigoHID, teclado. | Versión 11.75.0 observada. |
| **PyAV/FFmpeg** | Decodificación H.264. | Wheels de `av`. |
| **GBox** | Firmar e instalar el IPA. | Certificado de pago del usuario. |
| **GitHub Actions / Codemagic / CircleCI** | Compilar el IPA sin Mac. | Repositorio y cuenta. |
| **Arduino CLI / esptool** | Compilar y flashear el ESP32. | Solo para el fallback. |

### 4.11. Empaquetado

Comando efectivo de `scripts/build_exe.ps1`:

```
pyinstaller --noconfirm --clean --name iPhoneBridge --onefile --windowed
  --collect-all pymobiledevice3
  --collect-all pmd_pytcp
  --collect-all pmd_net_addr
  --collect-all pmd_net_proto
  --collect-all av
  --copy-metadata pyimg4
  --hidden-import serial.tools.list_ports
  --exclude-module PySide6.QtWebEngineCore ... (etc.)
  run_pc.py
```

- `iPhoneBridge.spec` se regenera en cada build y **está ignorado por Git**.
- El `.exe` de `dist\` y el del Escritorio son del build **antiguo** (12/12 15:19), sin la corrección.
- El build con `--copy-metadata pyimg4` **no llegó a terminar**; el log se corta en `hook-PIL.SpiderImagePlugin.py` y el proceso se detuvo.

### 4.12. Pruebas existentes

**No hay carpeta de tests ni framework de tests.** Las comprobaciones han sido manuales y puntuales:

- Compilación de módulos Python.
- Importaciones.
- Ciclo de vida de `_CommandQueue`.
- Mapeo de `VideoView` en modo offscreen.
- Arranque de la UI en modo fuente y estados.
- Lectura del stream con `probe_stream.py` (artefacto temporal, no está en el repo).
- Espejo en vivo (~30 fps, frames reales).
- Montaje de DDI y apertura del puerto 5000.
- Build de IPA en CI y descarga del artefacto.

**No consta** una prueba automatizada de control HID, teclado, reconexión o del `.exe` final.

---

## 5. Catálogo de funciones

> Cada ficha indica **qué hace**, **por qué se quería**, **cómo debería funcionar**, **cómo está implementada**, **archivos**, **problemas**, **qué falta** y **estado**. “Solicitada” significa que consta como objetivo del usuario; “técnica” significa que es una solución necesaria para cumplir un objetivo.

### 5.1. F-01 — Ver la pantalla del iPhone en el PC por USB

| Campo | Contenido |
|---|---|
| Qué hace | Muestra en una ventana de Windows la pantalla del iPhone en tiempo real. |
| Por qué | Es el objetivo central del proyecto. |
| Cómo debería funcionar | Captura completa → codificación → USB → decodificación → ventana. |
| Implementación | ReplayKit + VideoToolbox + TCP 5000 + usbmux + PyAV + PySide6. |
| Archivos | `ios/BroadcastExtension/*`, `pc/usb_tunnel.py`, `pc/video_receiver.py`, `pc/decoder.py`, `pc/video_view.py`. |
| Problemas | Ninguno grave para vídeo; el `.exe` actual no arranca por otro motivo. |
| Falta | Nada para la función básica; sí medir latencia formalmente. |
| Estado | **VERIFICADO** en vivo (~30 fps, frames reales). |

### 5.2. F-02 — Capturar toda la pantalla, incluso fuera de la app

| Campo | Contenido |
|---|---|
| Qué hace | La extensión de ReplayKit captura la pantalla completa del sistema, no solo una app. |
| Por qué | El usuario quiere usar el iPhone completo desde el PC. |
| Cómo debería funcionar | `RPBroadcastSampleHandler` recibe samples de vídeo de todo el display. |
| Implementación | `SampleHandler.swift` procesa `.video`; `FrameServer` sirve los frames. |
| Archivos | `ios/BroadcastExtension/SampleHandler.swift`, `FrameServer.swift`. |
| Problemas | Si el iPhone se bloquea, la pantalla se pone negra; hay que desactivar el bloqueo automático. |
| Falta | Nada. |
| Estado | **VERIFICADO** indirectamente (el espejo mostraba la pantalla completa). |

### 5.3. F-03 — Codificar H.264 por hardware

| Campo | Contenido |
|---|---|
| Qué hace | Codifica los frames en H.264 Main con VideoToolbox, sin B-frames, keyframe cada ~1 s. |
| Por qué | Baja latencia y bajo consumo; H.264 es fácil de decodificar en el PC. |
| Cómo debería funcionar | `VTCompressionSession` en tiempo real, 60 fps objetivo, 12 Mbps, prioridad a velocidad. |
| Implementación | `H264Encoder.swift`; SPS/PPS reinyectados por `AnnexB.swift`. |
| Archivos | `H264Encoder.swift`, `AnnexB.swift`. |
| Problemas | El bitrate es fijo (12 Mbps); no se adapta a la red/cable. |
| Falta | Un ajuste de bitrate/calidad si hiciera falta. |
| Estado | **VERIFICADO** (el stream se decodificó y se vio). |

### 5.4. F-04 — Servidor TCP y protocolo de frames

| Campo | Contenido |
|---|---|
| Qué hace | Abre el puerto 5000 en el iPhone y envía mensajes tipados. |
| Por qué | Es el transporte de vídeo por USB. |
| Cómo debería funcionar | `[type u8][length u32 BE][payload]`; 0x01 vídeo, 0x02 config. |
| Implementación | `FrameServer.swift`, `pc/protocol.py`. |
| Archivos | Ambos. |
| Problemas | Sin autenticación/cifrado (aceptable por USB); config no se reenvía a clientes tardíos. |
| Falta | Nada crítico. |
| Estado | **VERIFICADO**. |

### 5.5. F-05 — Túnel USB en proceso (sin CLI externa)

| Campo | Contenido |
|---|---|
| Qué hace | Reenvía `127.0.0.1:5000` al puerto 5000 del iPhone por USB. |
| Por qué | El `.exe` debe ser autónomo; no depender de una terminal. |
| Cómo debería funcionar | `UsbmuxTcpForwarder` dentro del proceso, con fallback a CLI. |
| Implementación | `UsbTunnel` con hilo + event loop; `listening_event`; `require_usb=True`. |
| Archivos | `pc/usb_tunnel.py`. |
| Problemas | La pila PyTCP es global; un solo túnel por proceso. No se probó con varios. |
| Falta | Probar reconexión del túnel tras desenchufar/enchufar. |
| Estado | **VERIFICADO** para el vídeo. |

### 5.6. F-06 — Decodificar y mostrar el vídeo

| Campo | Contenido |
|---|---|
| Qué hace | Convierte H.264 Annex-B en frames BGRA y los pinta. |
| Por qué | Es la salida visible para el usuario. |
| Cómo debería funcionar | PyAV parsea/decodifica; downscale a 900 px de ancho; `QImage` a la ventana. |
| Implementación | `H264Decoder`, `VideoReceiver`, `VideoView`. |
| Archivos | `pc/decoder.py`, `pc/video_receiver.py`, `pc/video_view.py`. |
| Problemas | Copies de frames en Python; el downscale mitiga. |
| Falta | Nada crítico. |
| Estado | **VERIFICADO**. |

### 5.7. F-07 — Reconexión automática del vídeo y backoff

| Campo | Contenido |
|---|---|
| Qué hace | Si el stream se corta o se congela, vuelve a conectar. |
| Por qué | Evitar quedarse con una imagen congelada y evitar agotar puertos efímeros. |
| Cómo debería funcionar | Timeout de 5 s; 4 timeouts (~20 s) → cerrar; backoff 0,25 s si hubo datos, 2 s si no. |
| Implementación | `VideoReceiver._run`, `_read_exact`. |
| Archivos | `pc/video_receiver.py`. |
| Problemas | El bug de agotamiento de puertos se observó y se corrigió; falta una prueba de estrés larga. |
| Falta | Verificar en una sesión de horas. |
| Estado | **PARCIAL** (corrección implementada; validación a largo plazo pendiente). |

### 5.8. F-08 — Iniciar la transmisión desde la app iOS

| Campo | Contenido |
|---|---|
| Qué hace | La app muestra el picker del sistema para elegir `BroadcastExtension`. |
| Por qué | ReplayKit exige que el usuario inicie la transmisión. |
| Cómo debería funcionar | `RPSystemBroadcastPickerView` con `preferredExtension`. |
| Implementación | `BroadcastPickerButton` en `AppMain.swift`. |
| Archivos | `ios/App/AppMain.swift`. |
| Problemas | El texto de la app todavía menciona ESP32/F8. |
| Falta | Actualizar el copy. |
| Estado | **VERIFICADO** (se inició la transmisión). |

### 5.9. F-09 — Control absoluto de toque con el ratón

| Campo | Contenido |
|---|---|
| Qué hace | El puntero del PC se convierte en un dedo en coordenadas normalizadas. |
| Por qué | Es la experiencia deseada: como un escritorio remoto. |
| Cómo debería funcionar | Movimiento → posición; clic → START; soltar → END; coordenadas 0..1. |
| Implementación | `VideoView` + `UsbHid` + `IndigoHIDService.send_digitizer`. |
| Archivos | `pc/video_view.py`, `pc/usb_hid.py`. |
| Problemas | La integración completa no se ha probado en vivo. |
| Falta | Prueba real de clic, arrastre y coordenadas en distintas zonas. |
| Estado | **PARCIAL** (hay evidencia puntual de un tap HID; la UI completa no está verificada). |

### 5.10. F-10 — Arrastrar y soltar (drag)

| Campo | Contenido |
|---|---|
| Qué hace | Mantener el clic izquierdo y mover el ratón desliza el dedo por la pantalla. |
| Por qué | Necesario para scroll, arrastrar iconos, sliders, etc. |
| Cómo debería funcionar | `touch_down` al pulsar; `touch_move` en cada movimiento; `touch_up` al soltar. |
| Implementación | `VideoView.mouseMoveEvent/mousePressEvent/mouseReleaseEvent`; cola y `send_digitizer`. |
| Archivos | `pc/video_view.py`, `pc/usb_hid.py`. |
| Problemas | No probado; si se suelta fuera de la imagen se usa la última posición. |
| Falta | Prueba en apps reales (scroll de listas, sliders, arrastrar iconos). |
| Estado | **IMPLEMENTADO / NO VERIFICADO**. |

### 5.11. F-11 — Rueda del ratón como desplazamiento

| Campo | Contenido |
|---|---|
| Qué hace | La rueda hace un swipe vertical en la posición del puntero. |
| Por qué | No hay rueda nativa en iOS; el swipe es la analogía. |
| Cómo debería funcionar | `scroll(x, y, ±1)` → `drag` de 0,32 de recorrido en 0,16 s. |
| Implementación | `UsbHid.scroll`, `VideoView.wheelEvent`. |
| Archivos | `pc/usb_hid.py`, `pc/video_view.py`. |
| Problemas | No imita la inercia nativa; la dirección puede requerir ajuste según la app. |
| Falta | Probar y ajustar distancia/duración. |
| Estado | **IMPLEMENTADO / NO VERIFICADO**. |

### 5.12. F-12 — Clic derecho como pulsación larga

| Campo | Contenido |
|---|---|
| Qué hace | El botón derecho del ratón equivale a mantener pulsado 0,7 s en iOS. |
| Por qué | iOS no tiene clic derecho; la pulsación larga abre menús contextuales. |
| Cómo debería funcionar | `IndigoHIDService.tap(x, y, hold=0.7)`. |
| Implementación | `VideoView.mousePressEvent` + `UsbHid.press`. |
| Archivos | Ambos. |
| Problemas | No probado; 0,7 s puede ser corto/largo según la app. |
| Falta | Verificar en menús contextuales y ajustar si hace falta. |
| Estado | **IMPLEMENTADO / NO VERIFICADO**. |

### 5.13. F-13 — Teclado del PC escribe en el iPhone

| Campo | Contenido |
|---|---|
| Qué hace | Convierte pulsaciones del PC en eventos HID de teclado en iOS. |
| Por qué | El usuario quiere usar el teclado físico. |
| Cómo debería funcionar | Abrir `touch_session`, crear servicio de teclado, enviar usos HID; escribir texto y teclas especiales. |
| Implementación | `UsbHid._ensure_keyboard`, `_send_usage`, `_type`, `_special_key`; `VideoView.keyPressEvent`. |
| Archivos | `pc/usb_hid.py`, `pc/video_view.py`. |
| Problemas | Requiere el “auth gate” del HID virtual; puede iniciar un pequeño stream de media en el dispositivo. **No se sabe si convive con la transmisión activa.** |
| Falta | Prueba real con la transmisión encendida; verificar mayúsculas, símbolos y teclas especiales. |
| Estado | **IMPLEMENTADO / NO VERIFICADO**. |

### 5.14. F-14 — Acentos y caracteres no ASCII

| Campo | Contenido |
|---|---|
| Qué hace | Traduce caracteres que el layout US no puede escribir. |
| Por qué | El usuario escribe en español. |
| Cómo debería funcionar | `ñ→n`, `ü→u`, `¿→?`, `¡→!`, `º→o`, `ª→a`, `€→EUR`; elimina diacríticos. |
| Implementación | `_plain()` en `usb_hid.py`. |
| Archivos | `pc/usb_hid.py`. |
| Problemas | Pierde la tilde: “acción” se escribe “accion”. No hay emoji. |
| Falta | Decidir si se acepta la transliteración o se busca un layout español real. |
| Estado | **IMPLEMENTADO / NO VERIFICADO**; comportamiento limitado por diseño. |

### 5.15. F-15 — Puntero visual sobre el vídeo

| Campo | Contenido |
|---|---|
| Qué hace | Dibuja un anillo en la posición del ratón sobre la imagen. |
| Por qué | El usuario debe ver dónde va a tocar, como en un escritorio remoto. |
| Cómo debería funcionar | Círculo blanco de 2 px, relleno negro translúcido, radio 9, solo en modo absoluto y con el cursor dentro. |
| Implementación | `VideoView.paintEvent`. |
| Archivos | `pc/video_view.py`. |
| Problemas | Es una ayuda visual, no el cursor real de iOS; puede tapar contenido pequeño. |
| Falta | Validar visualmente en la ventana real. |
| Estado | **IMPLEMENTADO / NO VERIFICADO** visualmente (hay smoke test offscreen del mapeo). |

### 5.16. F-16 — Modo relativo con F8 (fallback ESP32)

| Campo | Contenido |
|---|---|
| Qué hace | Captura el ratón, lo oculta y envía movimiento relativo; F8 entra/sale. |
| Por qué | Es la única opción si se usa el ESP32. |
| Cómo debería funcionar | `grabMouse`/`grabKeyboard`, recentrar, sensibilidad, botones. |
| Implementación | `VideoView.set_control`, `mouseMoveEvent`, `keyPressEvent`; `InputBridge`. |
| Archivos | `pc/video_view.py`, `pc/input_bridge.py`, `pc/app.py`. |
| Problemas | F8 está desactivado en modo absoluto; la documentación antigua lo presenta como modo principal. |
| Falta | Reverificar con un ESP32 real si se quiere conservar el fallback. |
| Estado | **PARCIAL**; implementado y conectado, pero no reverificado en esta sesión. |

### 5.17. F-17 — Fallback ESP32 (firmware y flasheo)

| Campo | Contenido |
|---|---|
| Qué hace | Convierte un ESP32 en teclado/ratón BLE para iOS. |
| Por qué | Alternativa sin servicios de desarrollo; control nativo por Bluetooth. |
| Cómo debería funcionar | PC → serial JSON → ESP32 → BLE HID → iOS/AssistiveTouch. |
| Implementación | `esp32_hid.ino`, `build_firmware.ps1`, `flash_esp32.ps1`, `input_bridge.py`. |
| Archivos | `firmware/esp32_hid/*`, `scripts/*`, `pc/input_bridge.py`. |
| Problemas | Requiere hardware, emparejamiento y modo relativo; no es la vía principal. |
| Falta | Confirmar que el `.bin` del Escritorio corresponde al firmware actual y que el emparejamiento sigue funcionando. |
| Estado | **PARCIAL**; código y `.bin` existen (1.201.968 bytes), pero no se probó en esta sesión. |

### 5.18. F-18 — Montaje automático de la imagen de desarrollador (DDI)

| Campo | Contenido |
|---|---|
| Qué hace | Monta la DDI necesaria para los servicios CoreDevice. |
| Por qué | Sin DDI, `IndigoHIDService` no abre. |
| Cómo debería funcionar | Intentar Indigo; si falla, `auto_mount(rsd)` y reintentar. |
| Implementación | `UsbHid._connect`. |
| Archivos | `pc/usb_hid.py`. |
| Problemas | La DDI se pierde al reiniciar el iPhone; el primer montaje puede tardar y requiere red/DDI local. |
| Falta | Probar tras reiniciar el iPhone y con el iPhone desbloqueado. |
| Estado | **VERIFICADO** que la DDI se montó; el camino automático completo tras reinicio no está verificado. |

### 5.19. F-19 — Reconexión del control USB

| Campo | Contenido |
|---|---|
| Qué hace | Si el control falla, cierra y reintenta la conexión con backoff. |
| Por qué | El cable/DDI/servicio pueden fallar; no debe requerir reiniciar la app. |
| Cómo debería funcionar | `_reconnect` → teardown → `_connect_forever` (0,5 s a 5 s). |
| Implementación | `UsbHid`. |
| Archivos | `pc/usb_hid.py`. |
| Problemas | No probado; un fallo de teclado no debe tumbar el ratón (ya está aislado). |
| Falta | Probar desenchufar/enchufar y pulsar “Reconectar control”. |
| Estado | **IMPLEMENTADO / NO VERIFICADO**. |

### 5.20. F-20 — Interfaz de estado y botones

| Campo | Contenido |
|---|---|
| Qué hace | Muestra el estado del túnel, vídeo y control; permite iniciar/reconectar. |
| Por qué | El usuario no es técnico; necesita feedback claro. |
| Cómo debería funcionar | Etiqueta de estado, etiqueta USB, botones grandes, pista de uso. |
| Implementación | `MainWindow` en `app.py`. |
| Archivos | `pc/app.py`. |
| Problemas | No hay barra de progreso ni diagnóstico detallado; los mensajes pueden ser crípticos. |
| Falta | Probar la ventana real y pulir textos. |
| Estado | **IMPLEMENTADO**; smoke test de UI en modo fuente/offscreen, no prueba visual final. |

### 5.21. F-21 — Registro de errores de arranque

| Campo | Contenido |
|---|---|
| Qué hace | Si la app falla al arrancar, escribe un log y muestra un diálogo. |
| Por qué | Un `.exe --windowed` no tiene consola; sin esto el fallo es invisible. |
| Cómo debería funcionar | Capturar excepción en `run()`, escribir `iPhoneBridge_error.log`, `QMessageBox`. |
| Implementación | `app.run`, `_report_startup_error`. |
| Archivos | `pc/app.py`. |
| Problemas | El crash de `pyimg4` ocurre en la cadena de importación/bootloader y puede no llegar a este manejador. |
| Falta | Verificar que el log se escribe en el `.exe` final. |
| Estado | **IMPLEMENTADO / NO VERIFICADO**. |

### 5.22. F-22 — Empaquetado en un único `.exe`

| Campo | Contenido |
|---|---|
| Qué hace | Genera `dist\iPhoneBridge.exe` sin requerir Python. |
| Por qué | Requisito explícito del usuario. |
| Cómo debería funcionar | PyInstaller onefile, dependencias collect-all, excludes, metadata de `pyimg4`. |
| Implementación | `scripts/build_exe.ps1`, `iPhoneBridge.spec`, `run_pc.py`. |
| Archivos | Script, spec, entrypoint. |
| Problemas | El `.exe` del Escritorio (127.219.397 bytes) **falla** con `No package metadata was found for pyimg4`; el rebuild con la corrección no terminó. |
| Falta | Rebuild completo y prueba de arranque. |
| Estado | **BLOQUEADO** hasta generar un binario válido. |

### 5.23. F-23 — Compilar el IPA sin Mac

| Campo | Contenido |
|---|---|
| Qué hace | Genera un `.ipa` sin firmar en CI macOS. |
| Por qué | El usuario no tiene Mac y GBox no compila. |
| Cómo debería funcionar | XcodeGen + xcodebuild sin firma + empaquetado Payload/ZIP. |
| Implementación | `scripts/build_ipa.sh`, GitHub Actions, Codemagic, CircleCI. |
| Archivos | Script y tres configuraciones de CI. |
| Problemas | Capacidad/sequías de runners; el script de reintentos mantiene 5 builds en cola. |
| Falta | Documentar qué vía funcionó exactamente y conservar el artefacto. |
| Estado | **VERIFICADO**: existe `iPhoneBridge-unsigned.ipa` (42.588 bytes) y el build se disparó en CircleCI. |

### 5.24. F-24 — Documentación y guía rápida

| Campo | Contenido |
|---|---|
| Qué hace | Explica instalación, uso y problemas. |
| Por qué | El usuario no es técnico y quiere pasos claros. |
| Cómo debería funcionar | Una guía corta para el usuario y documentación técnica separada. |
| Implementación | `README.md`, `docs/SETUP.md`, `docs/PROTOCOL.md`, `GUIA_RAPIDA.txt`. |
| Archivos | Los cuatro. |
| Problemas | **Contradicciones**: el repo presenta ESP32/F8 como principal; el Escritorio dice “NO hace falta ESP32”; la app iOS aún menciona ESP32/F8. |
| Falta | Unificar con la vía USB absoluta y marcar el ESP32 como opcional. |
| Estado | **PARCIAL**. |

### 5.25. F-25 — Configuración por JSON

| Campo | Contenido |
|---|---|
| Qué hace | Permite cambiar puertos, serial, sensibilidad y ancho de vídeo. |
| Por qué | Evitar recompilar para ajustes. |
| Cómo debería funcionar | `config.json` junto al ejecutable; valores por defecto si no existe. |
| Implementación | `Config.load/save`. |
| Archivos | `pc/config.py`, `pc/config.example.json`. |
| Problemas | Se lee del **directorio de trabajo**, no de la carpeta del `.exe`; los campos de ESP32 siguen en la plantilla. |
| Falta | Decidir si se busca junto al ejecutable; añadir `display_id` si se necesita. |
| Estado | **VERIFICADO** por código; no hay `config.json` real en el repo. |

### 5.26. F-26 — Autodetección del iPhone y cierre ordenado

| Campo | Contenido |
|---|---|
| Qué hace | Usa el primer iPhone si no se fija serial; cierra hilos y túneles al salir. |
| Por qué | Simplicidad para el usuario. |
| Cómo debería funcionar | `list_devices()`; `None` = primero; `closeEvent` limpia todo. |
| Implementación | `UsbTunnel`, `UsbHid`, `app.closeEvent`. |
| Archivos | `usb_tunnel.py`, `usb_hid.py`, `app.py`. |
| Problemas | Con varios iPhone conectados puede elegir el equivocado; el cierre no se probó con el `.exe`. |
| Falta | Probar multi-dispositivo y cierre limpio. |
| Estado | **PARCIAL**. |

### 5.27. Funciones solicitadas en el roadmap pero no implementadas

| Función | Estado | Nota |
|---|---|---|
| Selector H.265/HEVC | **PENDIENTE** | Menos bitrate; no implementado. |
| Audio del sistema (AAC/Opus) | **PENDIENTE** | No implementado; la extensión ignora audio. |
| Ajustes de sensibilidad/aceleración en la UI | **PENDIENTE** | Solo existe `mouse_sensitivity` en JSON para el modo relativo. |
| Reconexión automática del túnel | **PENDIENTE** | El vídeo reconecta; el túnel no se recrea solo. |
| Teclas multimedia y combinaciones (Ctrl/Alt/Shift) | **PENDIENTE** | Solo hay texto y teclas especiales; no hay modificadores. |
| Portapapeles compartido | **PENDIENTE** | No solicitado explícitamente; no implementado. |
| Transferencia de archivos | **PENDIENTE** | No solicitado; no implementado. |
| Pinch/zoom y multitáctil | **PENDIENTE** | El diseño actual es de un solo dedo. |
| Iniciar la transmisión desde el PC | **PARCIAL** | Se hizo un tap HID puntual; no está en la UI ni es un botón. |

---

## 6. Diseño e interfaz

### 6.1. Filosofía visual

El diseño aprobado es **oscuro, minimalista y funcional**, con el vídeo como protagonista y los controles relegados a una franja inferior. No hay animaciones, temas claros, ilustraciones ni menús profundos. La prioridad es que el usuario vea el iPhone grande y sepa qué hacer sin leer un manual.

### 6.2. Ventana del PC

| Elemento | Decisión |
|---|---|
| Tamaño inicial | **520×920** px. |
| Fondo de la ventana | Oscuro; el widget de vídeo usa `#0b0b0f`. |
| Distribución | Vídeo ocupa todo el espacio flexible; debajo, una rejilla de botones; luego estado, estado USB y pista. |
| Botones | `Iniciar todo` (ancho completo), `Túnel USB`, `Vídeo`, `Control USB`, `Reconectar control`. |
| Tipografía | La del sistema (Qt); no se carga una fuente personalizada. |
| Colores de texto | Estado `#c8c8d0`; estado USB `#8a8a99`; pista `#7f7f8c` a 11 px. |
| Animaciones | Ninguna. |
| Puntero | Anillo blanco de 2 px (`rgba(255,255,255,200)`) con relleno negro `rgba(0,0,0,90)`, radio 9. |
| Cursor | Flecha normal en modo absoluto; cursor oculto en modo relativo capturado. |
| Tooltip | En modo absoluto explica clic/arrastre/rueda/teclado. |
| Estado sin vídeo | Texto “Sin vídeo” centrado en gris. |
| Mensajes | “Listo. Pulsa «Iniciar todo».”, “Buscando vídeo…”, “Vídeo en directo”, “Control USB: conectado (ratón y teclado)”. |

### 6.3. App del iPhone

| Elemento | Decisión |
|---|---|
| Framework | SwiftUI. |
| Estructura | `NavigationStack` + `ScrollView` + `VStack` centrado. |
| Título | “iPhone → PC Bridge”, `.title.bold()`. |
| Subtítulo | Texto secundario centrado; **aún menciona ESP32 HID** (desactualizado). |
| Botón principal | `RPSystemBroadcastPickerView` de 84×84, sin botón de micrófono. |
| Instrucciones | Cuatro pasos con círculo numerado y texto; los pasos 2 y 4 aún hablan de túnel/receptor y F8. |
| Colores | Los del sistema; círculos con `Color.accentColor.opacity(0.18)`. |
| Animaciones | Ninguna. |
| Orientación | Vertical y horizontal (según `Info.plist`), aunque la UI está pensada para vertical. |

### 6.4. Flujo de experiencia de usuario

1. Conectar el iPhone por USB y desbloquearlo.
2. Aceptar “Confiar en este equipo”.
3. Abrir `iPhoneBridge.exe` en el PC.
4. Pulsar **Iniciar todo**.
5. Abrir **iPhone Bridge** en el iPhone.
6. Pulsar el botón redondo, elegir **BroadcastExtension** y **Iniciar transmisión**.
7. Ver la pantalla en el PC.
8. Mover el ratón sobre el vídeo; hacer clic, arrastrar, usar la rueda o escribir.
9. Si el control se queda pillado, pulsar **Reconectar control**.
10. Al terminar, cerrar la ventana (detiene túneles e hilos).

### 6.5. Decisiones aprobadas y rechazadas

| Decisión | Estado | Motivo |
|---|---|---|
| Tema oscuro con vídeo grande | **Aprobado** | Prioriza la pantalla y evita distracciones. |
| Puntero visual en modo absoluto | **Aprobado** | El usuario ve dónde toca. |
| Botones grandes y texto claro | **Aprobado** | Usuario no técnico. |
| Instrucciones dentro de la app iOS | **Aprobado** | Reduce la necesidad de manual. |
| ESP32/F8 como método principal | **Rechazado** | Mala experiencia; se sustituyó por USB absoluto. |
| Cursor relativo capturado por defecto | **Rechazado** | No es un escritorio remoto natural. |
| Documentación que dice “NO hace falta ESP32” en el Escritorio pero lo exige en el repo | **Rechazado** | Contradicción; hay que unificar. |
| Animaciones y efectos | **Rechazado** | No aportan y añaden complejidad. |
| Panel de ajustes visual | **No implementado** | Se dejó para más adelante; hoy se usa JSON. |

### 6.6. Inconsistencias visuales y de copy

- `ios/App/AppMain.swift` sigue diciendo “(ESP32 HID)” y “Pulsa F8”.
- `README.md` y `docs/SETUP.md` presentan el ESP32 como parte obligatoria.
- `GUIA_RAPIDA.txt` del repo (11/12) exige ESP32; la del Escritorio (12/12) dice que no hace falta.
- `pc/config.example.json` conserva campos de ESP32, aunque el control USB sea la vía principal.
- La app no muestra un indicador de “modo absoluto” más allá del tooltip y el anillo.

---

## 7. Historial de desarrollo

### 7.1. Git: hechos objetivos

- Rama única: `main`, con `origin/main`.
- **16 commits**, del 11 al 12 de diciembre de 2026.
- **Sin etiquetas** (`git tag` vacío).
- **Sin eliminaciones registradas** (`git log --diff-filter=D` vacío).
- Último commit: `8ee75c6` — “pc: back off video reconnect to avoid exhausting Windows ephemeral ports” (12/12 15:00:33 -0500).
- Árbol de trabajo actual: 4 archivos modificados (`pc/app.py`, `pc/video_receiver.py`, `pc/video_view.py`, `scripts/build_exe.ps1`) y 1 nuevo (`pc/usb_hid.py`).

### 7.2. Cronología de commits

| Commit | Fecha | Mensaje | Impacto |
|---|---|---|---|
| `c12b8ca` | 2026-12-11 | iPhone PC bridge | Commit inicial: app iOS, extensión, receptor PC, ESP32, docs, CI GitHub. 29 archivos, 1.807 líneas. |
| `ae30bca` | 2026-12-11 | CI: parametrizar runner de macOS | Permite elegir el label del runner. |
| `faff307` | 2026-12-11 | CI: usar macos-26 (Xcode 27, iOS 27) y seleccionar el Xcode más nuevo | Adapta el build al toolchain disponible. |
| `2d1b96a` | 2026-12-11 | PC: tunel USB en proceso, numpy, empaquetado .exe; firmware con libreria correcta; guia | Base del `.exe` autónomo y del túnel sin CLI. |
| `b621efa` | 2026-12-11 | PC: F8 global, arranque tolerante a fallos, log de errores y build que detecta fallos | Robustez de la UI y diagnóstico. |
| `1ceeb1c` | 2026-12-11 | CI: script de reintento automatico hasta compilar el .ipa | Nace `ci_build_until_success.ps1`. |
| `f8177c8` | 2026-12-11 | CI: mantener 3 compilaciones arm64 en cola y bajar el IPA solo | Mitiga la sequía de runners. |
| `760a52a` | 2026-12-11 | Firmware: nombre BLE "iPhone Bridge" con instancias propias | Mejora la identificación en Bluetooth. |
| `ee56fab` | 2026-12-11 | ESP32: scripts para compilar (arduino-cli) y flashear (esptool) sin Arduino IDE | Automatiza el firmware. |
| `dcf20a1` | 2026-12-11 | PC: reconexion automatica si el video se congela y F8 garantizado en modo control | Timeout/reconexión y seguridad de salida. |
| `9264211` | 2026-12-11 | Guia: anadir paso de programar el ESP32 con el .bin incluido | Documentación del flasheo. |
| `11f3cc7` | 2026-12-11 | CI vigilante: mantener 5 compilaciones en cola (sequia de runners macOS) | Sube la paralelización. |
| `beab76b` | 2026-12-11 | CI: configuracion de Codemagic (Mac M2 gratis) como alternativa a GitHub | Tercera vía de build. |
| `5caa0ab` | 2026-12-11 | CI: configuracion de CircleCI (macOS M4 Pro gratis) como tercera via | Cuarta vía (CircleCI). |
| `32471c5` | 2026-12-11 | CI: disparar compilacion en CircleCI (main) | Fuerza el primer build en CircleCI. |
| `8ee75c6` | 2026-12-12 | pc: back off video reconnect to avoid exhausting Windows ephemeral ports | Corrige el bucle de reconexión agresivo. |

### 7.3. Trabajo sin commit (12/12)

Según `git diff --stat`:

- `pc/app.py`: +81/−? (integración de `UsbHid`, señales, botones, import lazy).
- `pc/video_receiver.py`: +4 (estado “Vídeo en directo” y backoff 0,25/2 s).
- `pc/video_view.py`: +172/−? (modo absoluto, puntero, rueda, clic derecho, teclado, protección F8).
- `scripts/build_exe.ps1`: +4 (`--copy-metadata pyimg4`).
- `pc/usb_hid.py`: **nuevo**, 438 líneas, control USB CoreDevice/IndigoHID.

Este es el bloque de trabajo más importante que no está guardado en Git. **Riesgo:** si se pierde el equipo o se hace un checkout limpio, se pierde la implementación del control USB.

### 7.4. Etapas narrativas

#### Etapa 1 — Prototipo completo con ESP32 (11/12, mañana)

Se creó el repositorio con todas las piezas: app iOS, extensión, receptor, firmware, documentación y CI. El objetivo era demostrar que se podía ver la pantalla por USB y controlar con un ESP32 BLE.

#### Etapa 2 — Robustez del túnel y del `.exe` (11/12, mediodía)

Se movió el forwarder usbmux dentro del proceso, se añadió NumPy, se empaquetó con PyInstaller, se añadieron excludes, se mejoró el arranque tolerante a fallos y el log de errores.

#### Etapa 3 — Automatización del firmware y de la guía (11/12, tarde)

Se añadieron scripts para compilar/flashear el ESP32 sin Arduino IDE, se personalizó el nombre BLE y se documentó el paso del `.bin`.

#### Etapa 4 — CI para el IPA (11/12, tarde)

GitHub Actions primero; luego Codemagic y CircleCI para sortear la falta de runners macOS. Se añadió el script de reintentos y descarga del artefacto.

#### Etapa 5 — Corrección del vídeo (12/12, mañana/tarde)

Se detectó que la reconexión agresiva agotaba los puertos efímeros de Windows; se añadió backoff y timeout de silencio. Se añadió el estado “Vídeo en directo”.

#### Etapa 6 — Pivote al control USB absoluto (12/12, tarde; sin commit)

Se implementó `usb_hid.py`, se reescribió `video_view.py` para input absoluto, se integró en `app.py` y se añadió `--copy-metadata pyimg4` al build. El espejo seguía funcionando; el control no se pudo probar porque el iPhone se desconectó.

#### Etapa 7 — Empaquetado y crash (12/12, 15:19)

Se generó un `.exe` de 127 MB que falla con `No package metadata was found for pyimg4`. Se identificó la cadena de importación y se aplicó la corrección en el script; el rebuild se interrumpió y no se validó.

### 7.5. Archivos creados/modificados por etapa

| Etapa | Archivos principales |
|---|---|
| 1 | Todos los del commit inicial. |
| 2 | `pc/usb_tunnel.py`, `pc/decoder.py`, `run_pc.py`, `scripts/build_exe.ps1`, `iPhoneBridge.spec`. |
| 3 | `firmware/esp32_hid/esp32_hid.ino`, `scripts/build_firmware.ps1`, `scripts/flash_esp32.ps1`, `GUIA_RAPIDA.txt`. |
| 4 | `.github/workflows/ios.yml`, `codemagic.yaml`, `.circleci/config.yml`, `scripts/ci_build_until_success.ps1`. |
| 5 | `pc/video_receiver.py`. |
| 6 | `pc/usb_hid.py` (nuevo), `pc/app.py`, `pc/video_view.py`, `scripts/build_exe.ps1`. |
| 7 | `iPhoneBridge.spec` (regenerado, gitignored), `dist/iPhoneBridge.exe`, log de build. |

### 7.6. Qué se eliminó o se dejó de usar

- No hay eliminaciones en Git.
- El **ESP32** no se eliminó: sigue en el repo y en la app como fallback, pero dejó de ser la vía principal.
- El **modo relativo/F8** no se eliminó: queda para el fallback.
- El **`.bin` del ESP32** sigue en la carpeta de entrega.
- La **documentación antigua** no se borró; convive con la nueva y genera contradicciones.

---

## 8. Estado actual real: auditoría

### 8.1. Hechos del entorno en el momento de la auditoría

| Hecho | Evidencia |
|---|---|
| El iPhone **no está conectado** | `list_devices()` devolvió `[]` durante la comprobación. |
| El último `.exe` generado **no arranca** | Build del 12/12 15:19; error `No package metadata was found for pyimg4`. |
| El build con la corrección **no terminó** | El proceso de PyInstaller se detuvo; el log se corta en `hook-PIL.SpiderImagePlugin.py`. |
| El árbol de trabajo **tiene cambios sin commit** | 4 modificados + `pc/usb_hid.py` nuevo. |
| **No hay tests automatizados** | No existe carpeta `tests/` ni framework de test. |
| El IPA existe | `iPhoneBridge-unsigned.ipa`, 42.588 bytes, 11/12 13:50. |
| El firmware ESP32 existe | `iPhoneBridge-esp32.bin`, 1.201.968 bytes, 11/12 13:18. |
| El `.exe` de entrega existe | `iPhoneBridge.exe`, 127.219.397 bytes, 12/12 15:19. |
| Hay un token de CircleCI que debe revocarse | Se usó durante la configuración; no se reproduce su valor en este documento por seguridad. |

### 8.2. Semáforo por característica

| # | Característica | Estado | Evidencia / motivo |
|---:|---|---|---|
| 1 | Ver pantalla por USB | **COMPLETADA Y VERIFICADA** | Espejo en vivo ~30 fps, frames reales. |
| 2 | Captura de pantalla completa | **COMPLETADA Y VERIFICADA** | El espejo mostraba la pantalla completa. |
| 3 | H.264 por hardware | **COMPLETADA Y VERIFICADA** | Stream decodificado; `probe_stream.py` leyó H.264. |
| 4 | Servidor TCP :5000 | **COMPLETADA Y VERIFICADA** | Puerto abierto y frames recibidos. |
| 5 | Túnel usbmux en proceso | **COMPLETADA Y VERIFICADA** | El vídeo pasó por el túnel. |
| 6 | Decodificación y ventana | **COMPLETADA Y VERIFICADA** | Frames mostrados en la UI. |
| 7 | Reconexión de vídeo + backoff | **PARCIAL** | Corregido el agotamiento de puertos; falta prueba larga. |
| 8 | Picker de transmisión iOS | **COMPLETADA Y VERIFICADA** | Se inició la transmisión. |
| 9 | Toque absoluto desde el ratón | **PARCIAL** | Hay un tap HID puntual; la UI completa no se probó. |
| 10 | Arrastrar | **IMPLEMENTADO / NO VERIFICADO** | Código listo; sin prueba real. |
| 11 | Rueda/scroll | **IMPLEMENTADO / NO VERIFICADO** | Código listo; sin prueba real. |
| 12 | Clic derecho = pulsación larga | **IMPLEMENTADO / NO VERIFICADO** | Código listo; sin prueba real. |
| 13 | Teclado USB | **IMPLEMENTADO / NO VERIFICADO** | Código listo; no se probó con la transmisión activa. |
| 14 | Acentos/transliteración | **IMPLEMENTADO / NO VERIFICADO** | Lógica simple; pierde tildes por diseño. |
| 15 | Puntero visual | **IMPLEMENTADO / NO VERIFICADO** | Smoke test offscreen; no validación visual final. |
| 16 | Modo relativo F8 | **PARCIAL** | Código presente; no reverificado con ESP32. |
| 17 | Fallback ESP32 | **PARCIAL** | Firmware y `.bin` existen; no probado en esta sesión. |
| 18 | Montaje DDI | **VERIFICADO** | La DDI se montó; el camino tras reinicio no. |
| 19 | Reconexión del control USB | **IMPLEMENTADO / NO VERIFICADO** | Código listo; sin prueba. |
| 20 | UI de estado/botones | **IMPLEMENTADO** | Smoke test; no prueba visual final. |
| 21 | Log de errores de arranque | **IMPLEMENTADO / NO VERIFICADO** | No se comprobó en el `.exe` final. |
| 22 | `.exe` único | **BLOQUEADO** | El binario actual crashea; el rebuild no terminó. |
| 23 | IPA por CI | **COMPLETADA Y VERIFICADA** | IPA descargado; build disparado. |
| 24 | Documentación | **PARCIAL** | Contradicciones ESP32/F8 vs USB. |
| 25 | Configuración JSON | **VERIFICADO por código** | No hay `config.json` real. |
| 26 | Autodetección / multi-dispositivo | **PARCIAL** | Funciona con uno; varios sin probar. |
| 27 | HEVC | **PENDIENTE** | Roadmap. |
| 28 | Audio | **PENDIENTE** | Roadmap; no implementado. |
| 29 | Sensibilidad en UI | **PENDIENTE** | Solo JSON. |
| 30 | Multitáctil/pinch | **PENDIENTE** | Un solo dedo. |

### 8.3. Qué funciona hoy con certeza

- El **vídeo** por USB, con la app iOS instalada y la transmisión iniciada.
- El **túnel** de vídeo en proceso.
- La **decodificación** y la **ventana**.
- El **IPA** se compila en CI y se puede firmar con GBox.
- La **DDI** se puede montar y `IndigoHIDService` se puede abrir (al menos en la prueba registrada).
- El **tap HID** puntual para iniciar la transmisión.

### 8.4. Qué no funciona hoy con certeza

- El **`.exe` de entrega**: falla al arrancar por `pyimg4`.
- El **control completo desde la ventana**: no hay prueba en vivo.
- El **teclado con la transmisión activa**: no hay prueba de convivencia.
- La **documentación unificada**: no existe; hay versiones contradictorias.
- El **flujo de instalación final** para un usuario nuevo: no está probado de principio a fin con el `.exe` corregido.

### 8.5. Qué no se ha probado en absoluto

- Arrastrar, rueda y clic derecho en apps reales.
- Escribir texto largo, mayúsculas, símbolos y teclas especiales.
- Reiniciar el iPhone y comprobar el remontaje automático de la DDI.
- Desenchufar/enchufar el cable con la app abierta.
- Varios iPhone conectados.
- Varios clientes de vídeo simultáneos.
- Sesión de varias horas (fugas, puertos, memoria).
- Latencia objetiva con un instrumento.
- Rotación del iPhone y cambio de resolución.
- El `.exe` con `--selftest` después del rebuild.

### 8.6. Clasificación global

| Clasificación | Características |
|---|---|
| **COMPLETADA Y VERIFICADA** | Vídeo USB, captura completa, H.264, protocolo TCP, túnel, decodificación/ventana, picker, IPA por CI, DDI (montaje). |
| **IMPLEMENTADA PERO NO VERIFICADA** | Toque absoluto completo, arrastre, rueda, clic derecho, teclado, acentos, puntero, reconexión de control, log de arranque, selftest. |
| **PARCIALMENTE IMPLEMENTADA** | Reconexión de vídeo a largo plazo, modo relativo F8, fallback ESP32, documentación, multi-dispositivo, UI final. |
| **PENDIENTE** | HEVC, audio, sensibilidad en UI, combinaciones de teclas, portapapeles, archivos, pinch/multitáctil, iniciar transmisión desde el PC como botón. |
| **DESCARTADA** | Jailbreak, Wi-Fi como transporte principal, ESP32 como control principal, ratón relativo por defecto, compilar con GBox, runners de pago. |
| **BLOQUEADA** | `.exe` final (crash de `pyimg4` + rebuild interrumpido), prueba de control USB (iPhone desconectado). |

---

## 9. Problemas pendientes y limitaciones

### 9.1. P-01 — El `.exe` crashea por `pyimg4` (crítico)

- **Síntoma:** al abrir `iPhoneBridge.exe` aparece `Failed to execute script 'run_pc' due to unhandled exception: No package metadata was found for pyimg4`.
- **Cadena:** `pymobiledevice3.remote.core_device.hid_service` → `mobile_image_mounter` → `restore.img4` → `ipsw_parser` → `pyimg4/__init__.py` → `importlib.metadata`.
- **Causa:** PyInstaller no incluye los metadatos de distribución de `pyimg4`; el paquete los consulta en tiempo de importación.
- **Qué se intentó:** `--collect-all pymobiledevice3`; excludes de Qt; import lazy de `UsbHid`; `--copy-metadata pyimg4` en el script.
- **Resultado:** el `.exe` del Escritorio sigue siendo el build antiguo sin la corrección; el rebuild con la corrección se interrumpió y **no se validó**.
- **Qué falta:** ejecutar `scripts\build_exe.ps1` hasta el final, comprobar el tamaño/fecha, ejecutar `iPhoneBridge.exe --selftest` y abrir la GUI.
- **Prioridad:** **P0**.

### 9.2. P-02 — No hay un `.exe` válido para entregar

- **Síntoma:** el único binario disponible es el que crashea.
- **Impacto:** el usuario no puede usar la app sin instalar Python.
- **Qué se intentó:** build onefile con excludes y collect-all; corrección de metadatos.
- **Resultado:** bloqueado por el rebuild interrumpido.
- **Qué falta:** rebuild + prueba + copia al Escritorio.
- **Prioridad:** **P0**.

### 9.3. P-03 — El control USB no se ha probado en vivo

- **Síntoma:** no hay evidencia de clic/arrastre/rueda/teclado desde la ventana.
- **Causa:** el iPhone se desconectó (`list_devices() → []`) y no se pudo probar.
- **Qué se intentó:** se implementó `usb_hid.py`, se reescribió `video_view.py`, se integró en `app.py`; hay un tap HID puntual registrado.
- **Resultado:** implementación completa, verificación pendiente.
- **Qué falta:** matriz de pruebas con el iPhone conectado.
- **Prioridad:** **P0** después del rebuild.

### 9.4. P-04 — Convivencia teclado / transmisión de pantalla

- **Síntoma:** el teclado necesita `touch_session`, que abre un pequeño stream de media en el dispositivo; no se sabe si convive con la Broadcast Extension activa.
- **Riesgo:** que el teclado falle o que la transmisión se corte al escribir la primera tecla.
- **Qué se intentó:** abrir el teclado de forma lazy, solo en la primera tecla; aislar el fallo para no tumbar el ratón.
- **Resultado:** sin probar.
- **Qué falta:** prueba explícita: iniciar transmisión → escribir → comprobar que el vídeo sigue.
- **Prioridad:** **P0**.

### 9.5. P-05 — Documentación contradictoria

- **Síntoma:** el repo dice ESP32/F8; el Escritorio dice “NO hace falta ESP32”; la app iOS aún menciona ESP32.
- **Causa:** el pivote al control USB no se reflejó en todos los documentos.
- **Qué se intentó:** se actualizó la guía del Escritorio; no se actualizaron README/SETUP/GUIA del repo ni el copy de la app.
- **Resultado:** contradicción visible para el usuario.
- **Qué falta:** unificar y marcar el ESP32 como opcional.
- **Prioridad:** **P1**.

### 9.6. P-06 — Trabajo sin commit

- **Síntoma:** `pc/usb_hid.py` no está en Git; `app.py`, `video_view.py`, `video_receiver.py` y `build_exe.ps1` tienen cambios sin commit.
- **Riesgo:** pérdida del trabajo, imposibilidad de volver atrás, confusión sobre qué versión es la buena.
- **Qué se intentó:** nada todavía; el usuario pidió no modificar el proyecto durante la documentación.
- **Resultado:** riesgo abierto.
- **Qué falta:** revisar el diff, hacer commit y push; no mezclar con el rebuild si se quiere aislar.
- **Prioridad:** **P1**.

### 9.7. P-07 — Token de CircleCI expuesto

- **Síntoma:** se usó un token PAT de CircleCI durante la configuración.
- **Riesgo:** acceso no autorizado a la cuenta/CI si el token se filtró.
- **Qué se intentó:** nada todavía; se dejó para después.
- **Resultado:** pendiente.
- **Qué falta:** revocarlo en CircleCI y, si se necesita, crear uno nuevo con permisos mínimos. **No se reproduce el valor literal en este documento por seguridad.**
- **Prioridad:** **P1**.

### 9.8. P-08 — Arranque lento y tamaño del `.exe`

- **Síntoma:** onefile tarda ~15 s en arrancar y pesa ~127 MB.
- **Causa:** Python + Qt + PyAV + pymobiledevice3 + dependencias.
- **Impacto:** mala primera impresión; posible bloqueo de antivirus/SmartScreen.
- **Qué se intentó:** excludes de módulos pesados.
- **Resultado:** sigue siendo grande.
- **Qué falta:** aceptar el compromiso o evaluar `--onedir` (más rápido pero no es un solo archivo).
- **Prioridad:** **P2**.

### 9.9. P-09 — Pila PyTCP global

- **Síntoma:** `pmd_pytcp` mantiene una pila de usuario global al proceso.
- **Riesgo:** no se pueden abrir varios túneles de vídeo simultáneos; hay que cerrar con `aclose()`.
- **Qué se intentó:** un solo `UsbTunnel` por app; `stop()` lo cierra.
- **Resultado:** correcto para el caso actual; no probado con varios.
- **Qué falta:** documentar la limitación y probar apertura/cierre repetidos.
- **Prioridad:** **P2**.

### 9.10. P-10 — Agotamiento de puertos efímeros (corregido, vigilar)

- **Síntoma:** el receptor reconectaba miles de veces por segundo cuando el túnel aceptaba y cerraba al instante, agotando puertos de Windows y rompiendo usbmuxd.
- **Qué se intentó:** backoff 0,25 s si hubo datos, 2 s si no; timeout de 5 s; 4 timeouts (~20 s) → reconectar.
- **Resultado:** commit `8ee75c6`; falta prueba de estrés.
- **Qué falta:** sesión larga y monitorización de puertos.
- **Prioridad:** **P2**.

### 9.11. P-11 — DDI se pierde al reiniciar

- **Síntoma:** tras reiniciar el iPhone, la imagen de desarrollador puede no estar montada.
- **Qué se intentó:** `auto_mount` dentro de `_connect`, con reintento.
- **Resultado:** funciona en la prueba registrada; no se probó tras reinicio.
- **Qué falta:** prueba de ciclo completo.
- **Prioridad:** **P1**.

### 9.12. P-12 — Rotación y cambio de resolución

- **Síntoma:** el encoder se crea con el tamaño del primer frame; si el iPhone rota o cambia de resolución, el stream puede cambiar de dimensiones.
- **Riesgo:** el decoder puede manejar el cambio, pero la config no se reenvía y el mapeo del puntero podría descuadrarse.
- **Qué se intentó:** nada específico.
- **Resultado:** no probado.
- **Qué falta:** probar rotación y, si falla, recrear el encoder o actualizar la config.
- **Prioridad:** **P2**.

### 9.13. P-13 — Configuración y multi-dispositivo

- **Síntoma:** `Config.load()` lee `config.json` del directorio de trabajo; `device_serial=None` elige el primer iPhone.
- **Riesgo:** si se abre el `.exe` desde otra carpeta, ignora la config; con varios iPhone puede elegir el incorrecto.
- **Qué se intentó:** valores por defecto y autodetección.
- **Resultado:** aceptable para un solo iPhone.
- **Qué falta:** buscar la config junto al ejecutable y permitir elegir dispositivo.
- **Prioridad:** **P2**.

### 9.14. P-14 — Acentos, emoji y layout

- **Síntoma:** el layout US no tiene ñ/¿/¡; se translitera y se pierden tildes.
- **Qué se intentó:** `_plain()` con fallbacks.
- **Resultado:** funciona por diseño, pero no es escritura española perfecta.
- **Qué falta:** decidir si se acepta o se implementa un layout español.
- **Prioridad:** **P2**.

### 9.15. P-15 — Sin multitáctil, pinch, audio ni portapapeles

- **Síntoma:** el diseño actual es de un solo dedo; no hay gestos de pellizco, audio del sistema, portapapeles ni transferencia de archivos.
- **Impacto:** algunas apps (mapas, fotos, zoom) no se manejan igual que en el iPhone.
- **Qué se intentó:** nada; está en el roadmap.
- **Resultado:** pendiente.
- **Qué falta:** decidir prioridad con el usuario.
- **Prioridad:** **P2/P3**.

### 9.16. P-16 — Firma y caducidad

- **Síntoma:** el IPA sin firmar depende de GBox/Sideloadly; con Apple ID gratis caduca a los 7 días; con GBox de pago no caduca salvo revocación.
- **Impacto:** el usuario debe reinstalar si cambia la firma o Apple revoca el certificado.
- **Qué se intentó:** usar el certificado de pago de GBox.
- **Resultado:** funciona mientras el certificado siga activo.
- **Qué falta:** documentar el proceso de renovación y conservar el IPA.
- **Prioridad:** **P1**.

### 9.17. P-17 — Latencia no medida formalmente

- **Síntoma:** el README afirma ~60–120 ms; la prueba en vivo hablaba de ~30 fps; no hay medición instrumental.
- **Riesgo:** prometer una cifra que no se sostiene.
- **Qué se intentó:** ninguna medición formal.
- **Resultado:** cifra orientativa, no verificada.
- **Qué falta:** medir con un contador visual o timestamps; ajustar la documentación.
- **Prioridad:** **P2**.

### 9.18. P-18 — Sin tests automatizados

- **Síntoma:** no hay `tests/`, ni CI de Python, ni pruebas de humo automatizadas.
- **Riesgo:** regresiones al tocar el protocolo, el túnel o el input.
- **Qué se intentó:** smoke tests manuales.
- **Resultado:** cobertura baja.
- **Qué falta:** tests mínimos de protocolo, cola, mapeo y decodificación; un test de arranque del `.exe`.
- **Prioridad:** **P2**.

### 9.19. P-19 — Capacidad de los runners macOS

- **Síntoma:** los runners gratuitos se cancelan o tardan por falta de capacidad.
- **Qué se intentó:** GitHub Actions, Codemagic, CircleCI, 3–5 builds en cola, reintentos.
- **Resultado:** se consiguió el IPA, pero el proceso es frágil.
- **Qué falta:** documentar la vía que funcionó y conservar el artefacto; no depender de builds repetidos.
- **Prioridad:** **P2**.

### 9.20. P-20 — SmartScreen/antivirus (riesgo, no confirmado)

- **Síntoma:** un `.exe` PyInstaller sin firma puede ser marcado por Windows SmartScreen o antivirus.
- **Impacto:** el usuario podría ver una advertencia al abrirlo.
- **Qué se intentó:** nada.
- **Resultado:** no confirmado.
- **Qué falta:** probar en un PC limpio; opcionalmente firmar el ejecutable (sugerencia, no requisito).
- **Prioridad:** **P3**.

---

## 10. Preferencias e instrucciones del usuario

> **Sobre las citas.** Las instrucciones literales de conversaciones anteriores no están disponibles. Las que aparecen entre comillas son de la misión actual (documentación) o paráfrasis fieles del resumen histórico. Se indica cuál es cuál.

### 10.1. Perfil y forma de trabajar

- El usuario **no es técnico**. Prefiere instrucciones paso a paso, claras, sin jerga innecesaria.
- Quiere que **el asistente haga las operaciones del iPhone** siempre que sea posible; no quiere ser él quien toque archivos, terminales o configuraciones delicadas.
- Habla **español**; la documentación y la UI deben estar en español.
- Valora que se le explique **qué se va a hacer antes de hacerlo** y que no se le prometa algo que no está probado.
- Prefiere **resultados visibles y simples** antes que arquitecturas elegantes.

### 10.2. Preferencias de producto

| Preferencia | Detalle |
|---|---|
| **Un solo `.exe`** | El usuario no quiere instalar Python ni dependencias. |
| **Gratuito** | Servicios gratuitos siempre que sea posible; ya paga GBox. |
| **Sin jailbreak** | Restricción firme. |
| **Por USB** | Mejor latencia y estabilidad que Wi-Fi; además evita depender de la red. |
| **Ratón y teclado reales** | Quiere manejar el iPhone como un escritorio remoto. |
| **Puntero absoluto** | El cursor debe ir donde él lo pone, no un cursor relativo que hay que “capturar”. |
| **Teclado cómodo** | Escribir en español; idealmente con acentos. |
| **Pocos botones** | La ventana debe ser simple: iniciar, ver, controlar, reconectar. |
| **Hardware mínimo** | El ESP32 debe ser opcional, no obligatorio. |
| **Baja latencia** | La sensación debe ser fluida. |
| **Que “funcione”** | Prioriza que el flujo completo funcione sobre funciones avanzadas. |

### 10.3. Nivel de calidad esperado

- **No afirmar que algo funciona sin haberlo probado.** Distinguir “implementado” de “verificado”.
- **No romper lo que ya funciona.** El vídeo por USB es la base; cualquier cambio de control debe preservarlo.
- **Probar en el dispositivo real**, no solo en teoría.
- **Mantener la documentación sincronizada** con el comportamiento real.
- **Mensajes de error útiles**, no trazas crípticas.
- **Arranque tolerante a fallos**: si el control falla, la ventana y el vídeo deben seguir abriéndose.
- **No introducir dependencias o pasos manuales** si se pueden evitar.

### 10.4. Cosas que no le gustan

- Tener que abrir una terminal o instalar Python.
- Que el `.exe` no arranque o falle sin explicación.
- Documentación que dice una cosa y la app hace otra.
- Tener que comprar hardware extra (ESP32) si hay una vía por USB.
- El cursor relativo que se queda “atrapado” y hay que recentrar.
- Perder tiempo con builds de CI que se cancelan.
- Que se le pidan acciones técnicas en el iPhone que podría hacer el asistente.
- Promesas de “cero latencia” o resultados no comprobados.

### 10.5. Decisiones que deben respetarse

Salvo que el usuario lo pida expresamente, **no cambiar sin consultar**:

1. **Vía de vídeo:** ReplayKit + VideoToolbox + H.264 + TCP 5000 + usbmux + PyAV.
2. **Vía de control principal:** USB CoreDevice/IndigoHID con coordenadas absolutas.
3. **Fallback:** ESP32 BLE HID y modo relativo F8, solo como opción.
4. **Empaquetado:** PyInstaller onefile, sin instalador.
5. **Firma iOS:** IPA sin firmar + GBox (o Sideloadly como alternativa).
6. **Bundle IDs** `com.example.iphonebridge` y `.broadcast`.
7. **Puerto 5000** y formato de protocolo `[type][length][payload]`.
8. **Nombre del producto:** “iPhone Bridge” / “iPhone → PC Bridge”.
9. **Estructura del repo** (`ios/`, `pc/`, `firmware/`, `scripts/`, `docs/`).
10. **Gratuidad** de los servicios; no introducir servicios de pago sin necesidad.

### 10.6. Cosas que no deben modificarse sin consultar

- El protocolo de vídeo y el puerto (rompería compatibilidad con el IPA ya instalado).
- El significado del clic izquierdo/derecho/rueda en modo absoluto.
- El flujo de instalación con GBox.
- La carpeta de entrega del Escritorio y su contenido.
- El firmware del ESP32 si el usuario no lo usa.
- Las credenciales, tokens o certificados.
- Cualquier borrado de archivos o historial de Git.

### 10.7. Instrucciones literales de la misión actual

De la misión de documentación (cita literal, fragmentos):

> “Tu objetivo NO es modificar el proyecto, programar nuevas funciones ni corregir errores todavía.”

> “Tu objetivo es recopilar y documentar absolutamente todo lo que sabes sobre este proyecto para transferirle el contexto a otro asistente de inteligencia artificial que trabajará conmigo en su desarrollo.”

> “No omitas solicitudes anteriores simplemente porque después hayamos hablado de otras funciones.”

> “No confundas una función solicitada con una función terminada.”

> “No inventes resultados ni afirmes que algo funciona si no lo has probado.”

> “No inventar información que no puedas comprobar.”

> “Diferenciar lo que yo solicité de lo que tú sugeriste.”

> “Identificar contradicciones entre instrucciones antiguas y nuevas.”

> “Conservar las decisiones más recientes sin borrar el contexto histórico.”

> “Si no tienes acceso a una conversación anterior, indícalo claramente. No inventes que has revisado conversaciones que no puedes consultar.”

> “IMPORTANTE: Tu única tarea es preparar esta transferencia de conocimiento. No programes, no elimines archivos y no modifiques el proyecto.”

Estas reglas siguen vigentes para el próximo asistente hasta que el usuario diga lo contrario.

### 10.8. Contradicciones antiguas vs. decisiones recientes

| Tema | Instrucción/ documento antiguo | Decisión reciente | Resolución |
|---|---|---|---|
| Control | ESP32 BLE HID, ratón relativo, F8 | USB absoluto con IndigoHID | **Gana USB absoluto**; ESP32 es fallback. |
| Guía rápida | Repo: “ESP32 ya programada y emparejada” | Escritorio: “NO hace falta ESP32” | **Gana la guía del Escritorio**; actualizar repo. |
| Copy de la app iOS | “(ESP32 HID)” y “Pulsa F8” | Control USB sin F8 | **Actualizar copy**; no cambia la funcionalidad. |
| README | “Sin jailbreak no se puede inyectar HID global por software; por eso ESP32” | CoreDevice HID por USB | **Matizar**: la vía USB usa servicios de desarrollo, no inyección global; el README está incompleto. |
| Latencia | “~60–120 ms” | ~30 fps observados, sin medición formal | **No afirmar cifra exacta** hasta medir. |
| Configuración | `config.example.json` con ESP32 | Control USB principal | **Mantener campos como fallback**, pero documentarlos como opcionales. |

---

## 11. Próximos pasos

> **No ejecutar todavía.** Este es un plan documentado, no una orden de implementación. El usuario decidirá cuándo y en qué orden.

### 11.1. Principios del plan

1. **Primero proteger el trabajo** (commit/backup) antes de tocar builds.
2. **Primero el `.exe`**, porque sin él el usuario no puede usar nada.
3. **Después el control real**, porque es la función que falta verificar.
4. **Después la documentación**, cuando el comportamiento esté estable.
5. **Al final, mejoras opcionales**, solo si el usuario las pide.

### 11.2. Fase 0 — Proteger el estado actual

| Paso | Acción | Criterio de aceptación | Dependencia |
|---:|---|---|---|
| 0.1 | Revisar `git diff` de `app.py`, `video_view.py`, `video_receiver.py`, `build_exe.ps1` y el nuevo `usb_hid.py`. | Diff revisado y entendido. | Ninguna. |
| 0.2 | Hacer commit del control USB y del fix de build (o crear una rama `usb-hid`). | Commit creado; `git status` limpio. | 0.1. |
| 0.3 | Hacer push a `origin/main` o a la rama. | Remoto actualizado. | 0.2. |
| 0.4 | Guardar una copia del `.exe` viejo y del IPA en la carpeta de entrega. | Artefactos conservados. | Ninguna. |

**Nota:** el usuario pidió no modificar el proyecto durante la documentación; estos pasos son para después.

### 11.3. Fase 1 — Rebuild y validación del `.exe` (P0)

| Paso | Acción | Criterio de aceptación | Dependencia |
|---:|---|---|---|
| 1.1 | Ejecutar `powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1` **sin interrumpirlo**. | Termina con código 0 y genera `dist\iPhoneBridge.exe`. | Fase 0. |
| 1.2 | Comprobar que el `.spec` incluye `copy_metadata('pyimg4')` y que el comando tiene `--copy-metadata pyimg4`. | Confirmado en el log/spec. | 1.1. |
| 1.3 | Ejecutar `dist\iPhoneBridge.exe --selftest`. | `selftest.txt` contiene `pymobiledevice3: ok`, `tcp_forwarder: ok`, `decoder: ok`, `usb_tunnel: ok`. | 1.1. |
| 1.4 | Abrir la GUI del `.exe` con el iPhone desconectado. | La ventana abre; no aparece el error de `pyimg4`; el log no tiene traceback. | 1.3. |
| 1.5 | Copiar el `.exe` validado a `C:\Users\Sebastian\Desktop\iPhoneBridge\`. | Artefacto actualizado con fecha nueva. | 1.4. |
| 1.6 | Repetir en un PC limpio si es posible. | Arranca sin SmartScreen bloqueante (o se documenta la advertencia). | 1.5. |

**Riesgo:** el build onefile tarda y puede parecer colgado; no matar el proceso antes de que termine. **No volver a interrumpirlo.**

### 11.4. Fase 2 — Prueba real del control USB (P0)

| Paso | Acción | Criterio de aceptación | Dependencia |
|---:|---|---|---|
| 2.1 | Conectar el iPhone, desbloquear y confiar en el equipo. | `list_devices()` devuelve el dispositivo; el túnel abre. | 1.4. |
| 2.2 | Iniciar la app iOS y la transmisión; abrir el `.exe` y pulsar **Iniciar todo**. | Vídeo en directo y “Control USB: conectado”. | 2.1. |
| 2.3 | Probar clic en varios puntos (esquinas, centro, iconos). | El toque cae donde se espera; no hay desplazamiento. | 2.2. |
| 2.4 | Probar arrastre (scroll de una lista, mover un icono, deslizar). | El gesto se reconoce y termina correctamente. | 2.3. |
| 2.5 | Probar rueda arriba/abajo. | La lista se desplaza en la dirección esperada (ajustar si está invertida). | 2.4. |
| 2.6 | Probar clic derecho en un icono/email/texto. | Aparece el menú contextual o la vista previa. | 2.3. |
| 2.7 | Probar teclado: letras, mayúsculas, números, símbolos, `ENTER`, `BACKSPACE`, flechas. | El texto aparece; las teclas especiales funcionan. | 2.2. |
| 2.8 | **Prueba crítica:** con la transmisión activa, escribir la primera tecla y comprobar que el vídeo no se corta. | Vídeo y teclado conviven. | 2.7. |
| 2.9 | Probar acentos y ñ. | Se escribe la transliteración esperada o se documenta la limitación. | 2.7. |
| 2.10 | Desenchufar/enchufar el cable y pulsar **Reconectar control**. | El control vuelve sin reiniciar la app. | 2.2. |
| 2.11 | Reiniciar el iPhone y repetir. | La DDI se monta sola; el control vuelve. | 2.10. |
| 2.12 | Dejar la sesión 30–60 minutos. | Sin fugas, sin puertos agotados, sin congelación. | 2.2. |

**Si algo falla:** capturar el mensaje exacto de la etiqueta de estado y el log; no cambiar varios parámetros a la vez.

### 11.5. Fase 3 — Documentación y entrega (P1)

| Paso | Acción | Criterio de aceptación | Dependencia |
|---:|---|---|---|
| 3.1 | Actualizar `GUIA_RAPIDA.txt` del repo con la versión USB del Escritorio. | Repo y Escritorio coinciden. | Fase 2. |
| 3.2 | Actualizar `README.md` y `docs/SETUP.md`: control USB principal, ESP32 opcional, F8 solo fallback. | No queda lenguaje que exija ESP32. | 3.1. |
| 3.3 | Actualizar el copy de `ios/App/AppMain.swift` (quitar “ESP32 HID” y “F8”). | La app explica el flujo real. | 3.1. |
| 3.4 | Actualizar `pc/config.example.json` con comentarios/estructura que distingan USB y ESP32. | Plantilla clara. | 3.1. |
| 3.5 | Añadir una sección de “Solución de problemas” con los errores reales (`pyimg4`, DDI, túnel, teclado). | El usuario puede autodiagnosticarse. | 3.2. |
| 3.6 | Revisar que la carpeta de entrega tenga `.exe`, `.ipa`, `.bin` y guía. | Entrega completa. | 1.5. |

### 11.6. Fase 4 — Limpieza y seguridad (P1)

| Paso | Acción | Criterio de aceptación | Dependencia |
|---:|---|---|---|
| 4.1 | Revocar el token de CircleCI usado. | Token inválido; CI sigue funcionando con uno nuevo si hace falta. | Ninguna. |
| 4.2 | Revisar que no haya secretos en el repo (`git grep` de tokens). | Sin secretos en archivos versionados. | 4.1. |
| 4.3 | Confirmar que `.gitignore` cubre `config.json`, `dist/`, `build/`, `out/`, logs y `.spec`. | Nada sensible se versiona. | 4.2. |
| 4.4 | Documentar el proceso de renovación de GBox. | Guía clara. | 3.6. |

### 11.7. Fase 5 — Mejoras opcionales (P2/P3)

Solo después de que lo anterior esté estable y probado:

| Mejora | Prioridad | Nota |
|---|---|---|
| Ajustes de sensibilidad/aceleración en la UI | P2 | Hoy solo `config.json`, y solo para modo relativo. |
| Rotación/resolución dinámica | P2 | Recrear encoder o actualizar config. |
| Reconexión automática del túnel | P2 | Hoy el vídeo reconecta; el túnel no. |
| Tests automatizados mínimos | P2 | Protocolo, cola, mapeo, arranque. |
| HEVC/H.265 | P3 | Menos bitrate; requiere cambios en iOS y PC. |
| Audio del sistema | P3 | Requiere captura y reproducción de audio. |
| Combinaciones Ctrl/Alt/Shift | P3 | Modificadores HID. |
| Pinch/zoom/multitáctil | P3 | Cambia el modelo de input. |
| Portapapeles/archivos | P3 | No solicitado; evaluar necesidad. |
| Firma/notarización del `.exe` | P3 | Reduce avisos de SmartScreen. |

### 11.8. Criterio de “terminado” para el usuario

Se puede considerar el objetivo cumplido cuando:

1. El usuario abre un único `.exe` y la ventana aparece sin errores.
2. Conecta el iPhone por USB y ve la pantalla.
3. Puede hacer clic, arrastrar, desplazar y escribir con el ratón/teclado.
4. El teclado funciona con la transmisión activa.
5. Si algo se desconecta, puede reconectar sin reiniciar.
6. La guía que tiene en la mano coincide con lo que hace la app.
7. No necesita ESP32, Python, terminal ni jailbreak.

---

## 12. Reglas de investigación, contradicciones y trazabilidad

### 12.1. Fuentes revisadas y qué se encontró

| Fuente | Contenido encontrado | Nivel de evidencia |
|---|---|---|
| `git log` | 16 commits, del 11 al 12/12/2026. | Alto (hecho). |
| `git status` | 4 modificados + 1 nuevo sin commit. | Alto. |
| `git diff --stat` | +222/−39 en 4 archivos. | Alto. |
| `README.md` | Visión general, stack, límites, roadmap; aún centrado en ESP32. | Alto (documento), pero desactualizado. |
| `docs/SETUP.md` | Instalación, CI, GBox, ESP32, uso, problemas. | Alto, desactualizado. |
| `docs/PROTOCOL.md` | Protocolo de vídeo y control. | Alto, coincide con el código. |
| `GUIA_RAPIDA.txt` (repo) | Guía con ESP32/F8. | Alto, desactualizada. |
| `GUIA_RAPIDA.txt` (Escritorio) | Guía sin ESP32, USB. | Alto, más reciente. |
| `pc/app.py` | UI, botones, señales, import lazy, log. | Alto. |
| `pc/usb_hid.py` | Control CoreDevice/IndigoHID completo. | Alto (código), no probado. |
| `pc/video_view.py` | Input absoluto/relativo, puntero, teclado. | Alto (código). |
| `pc/video_receiver.py` | Protocolo, decoder, reconexión, estados. | Alto (código). |
| `pc/usb_tunnel.py` | Forwarder en proceso y fallback. | Alto (código). |
| `pc/decoder.py` | PyAV, downscale, tolerancia a corruptos. | Alto. |
| `pc/input_bridge.py` | Protocolo serial ESP32. | Alto. |
| `pc/config.py` | Configuración y carga. | Alto. |
| `run_pc.py` | Entrypoint y selftest. | Alto. |
| `ios/BroadcastExtension/*` | Captura, encoder, Annex-B, servidor. | Alto. |
| `ios/App/AppMain.swift` | UI y picker. | Alto, copy desactualizado. |
| `ios/project.yml` | Targets, bundle IDs, deployment target. | Alto. |
| `firmware/esp32_hid/*` | Firmware y protocolo BLE. | Alto. |
| `scripts/*` | Build, flash, CI, reintentos. | Alto. |
| CI configs | GitHub/Codemagic/CircleCI. | Alto. |
| `iPhoneBridge.spec` | Spec con `copy_metadata('pyimg4')`. | Alto (generada por el último intento). |
| `dist/iPhoneBridge.exe` | Binario de 127 MB del build antiguo. | Alto. |
| Log del build interrumpido | Falla en `hook-PIL.SpiderImagePlugin.py`. | Alto. |
| Carpeta del Escritorio | `.exe`, `.ipa`, `.bin`, guía. | Alto. |
| Resumen de conversación | Historia, decisiones, bloqueos, próximos pasos. | Medio (resumen, no transcripción). |

### 12.2. Información histórica no disponible

No se ha podido consultar:

- Las **transcripciones completas** de las conversaciones anteriores a esta sesión.
- La **fecha exacta** del inicio del proyecto y del primer prototipo (Git empieza el 11/12/2026).
- Las **frases literales** del usuario sobre el producto (solo el resumen y la misión actual).
- La **atribución exacta** de cada idea técnica (usuario vs asistente).
- Los **prototipos o archivos descartados** que no llegaron a Git.
- Los **logs e IDs de ejecución** de GitHub Actions/Codemagic/CircleCI.
- La **confirmación de que el ESP32 funcionó** de principio a fin en algún momento.
- La **confirmación de que el teclado USB funcionó** alguna vez.
- **Mediciones de latencia** instrumentales.
- El motivo detallado de algunas decisiones (por ejemplo, por qué F8 quedó solo en modo relativo), más allá de lo que dice el resumen.
- Conversaciones mantenidas en otras herramientas o sesiones.
- El contenido exacto del token de CircleCI (se omite por seguridad; solo se sabe que debe revocarse).

### 12.3. Contradicciones detectadas y resolución propuesta

| # | Contradicción | Evidencia | Resolución |
|---:|---|---|---|
| 1 | README/SETUP/GUIA del repo dicen ESP32/F8; la app usa USB absoluto. | `README.md`, `docs/SETUP.md`, `GUIA_RAPIDA.txt` vs `pc/usb_hid.py`, `pc/app.py`. | **Gana el código actual**: USB absoluto principal; actualizar docs. |
| 2 | Guía del repo exige ESP32; guía del Escritorio dice que no hace falta. | Repo 11/12 vs Escritorio 12/12. | **Gana la guía del Escritorio**; es la más reciente. |
| 3 | La app iOS dice “ESP32 HID” y “Pulsa F8”. | `AppMain.swift`. | **Copy desactualizado**; la funcionalidad ya no lo exige. |
| 4 | README: “sin jailbreak no se puede inyectar HID global por software; por eso ESP32”. | `README.md` líneas 55–56. | **Matizar**: el control USB usa servicios de desarrollo de Apple, no inyección global; la frase es incompleta. |
| 5 | README promete ~60–120 ms; la prueba habla de ~30 fps. | `README.md` vs resumen. | **No afirmar latencia exacta** sin medición; 30 fps es una observación, no una garantía. |
| 6 | `config.example.json` incluye ESP32; la guía nueva dice que no hace falta. | `pc/config.example.json` vs guía del Escritorio. | **Mantener** como fallback, pero documentarlo como opcional. |
| 7 | El proyecto se llama de varias formas. | “iPhone → PC Bridge”, “iPhone PC Bridge”, `iPhoneBridge.exe`, `iPhone Bridge`, `iphone-bridge`. | No es un bug; usar el nombre completo en docs y el corto en binarios. |
| 8 | El encoder configura 60 fps; la observación fue ~30 fps. | `H264Encoder.swift` vs resumen. | El dispositivo/UI puede entregar 30; **no** cambiar la config sin medir. |
| 9 | El `.spec` actual tiene la corrección, pero el `.exe` no. | `iPhoneBridge.spec` vs `dist/iPhoneBridge.exe`. | El `.spec` se regeneró en el intento interrumpido; **el binario sigue siendo viejo**. |
| 10 | La documentación dice “un solo `.exe`”, pero el build actual no arranca. | Requisito vs estado real. | **Pendiente** hasta el rebuild. |

### 12.4. Hechos vs. inferencias

| Afirmación | Tipo | Base |
|---|---|---|
| El vídeo por USB funcionó en vivo. | Hecho registrado | Resumen histórico. |
| El control USB completo funciona. | **No demostrado** | Solo código + tap puntual. |
| El `.exe` actual crashea por `pyimg4`. | Hecho | Mensaje de error y build. |
| El rebuild con la corrección funcionaría. | **Inferencia razonable** | `--copy-metadata` es la solución estándar; no validado. |
| El teclado convive con la transmisión. | **Desconocido** | No probado. |
| La DDI se remonta sola tras reiniciar. | **Inferencia** | `auto_mount` está en el código; no probado tras reinicio. |
| El ESP32 sigue funcionando. | **Desconocido** | Código y `.bin` existen; no probado en esta sesión. |
| La latencia es 60–120 ms. | **No verificado** | Cifra del README, sin medición. |
| El IPA se instaló y la app abrió. | Hecho registrado | Resumen + guía + IPA. |

### 12.5. Cómo verificar cada afirmación importante

| Afirmación | Verificación |
|---|---|
| Vídeo | Conectar iPhone, iniciar transmisión, ver frames. |
| Control de toque | Clic en un icono conocido y comprobar que se abre. |
| Arrastre | Deslizar una lista y ver que se mueve. |
| Rueda | Desplazar una lista larga y comprobar dirección. |
| Clic derecho | Mantener en un icono y ver el menú contextual. |
| Teclado | Abrir Notas y escribir una frase con mayúsculas/símbolos. |
| Convivencia | Escribir con la transmisión activa y ver que el vídeo sigue. |
| `.exe` | `--selftest` + abrir la GUI + comprobar el log. |
| DDI tras reinicio | Reiniciar el iPhone, abrir la app y comprobar “Control USB conectado”. |
| Latencia | Medir con un contador o timestamps; no fiarse de la sensación. |

---

## 13. Apéndices

### 13.1. Apéndice A — Comandos útiles

Desde la raíz del repo:

```powershell
# Ejecutar desde el código fuente
.\.venv\Scripts\python.exe -m pc.main
# o
.\.venv\Scripts\python.exe run_pc.py

# Crear/actualizar el entorno
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r pc\requirements.txt pyinstaller

# Construir el .exe (incluye --copy-metadata pyimg4)
powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1

# Autotest del .exe (escribe selftest.txt junto al ejecutable)
dist\iPhoneBridge.exe --selftest

# Construir el IPA sin firmar (macOS/Linux con xcodebuild; no Windows)
bash scripts/build_ipa.sh

# Compilar el firmware ESP32 (arduino-cli)
powershell -ExecutionPolicy Bypass -File scripts\build_firmware.ps1

# Flashear el ESP32 (esptool)
powershell -ExecutionPolicy Bypass -File scripts\flash_esp32.ps1
powershell -ExecutionPolicy Bypass -File scripts\flash_esp32.ps1 -Port COM5

# Reintentar builds de CI y descargar el IPA
powershell -ExecutionPolicy Bypass -File scripts\ci_build_until_success.ps1
```

**Nota:** `build_ipa.sh` requiere macOS con Xcode y XcodeGen; no funciona en Windows.

### 13.2. Apéndice B — Referencia de configuración

`pc/config.example.json`:

```json
{
  "device_video_port": 5000,
  "local_video_port": 5000,
  "host": "127.0.0.1",
  "tunnel_command": ["pymobiledevice3", "usbmux", "forward", "{local}", "{device}"],
  "esp32_port": null,
  "esp32_baud": 115200,
  "mouse_sensitivity": 1.0,
  "scroll_step": 1,
  "max_display_width": 900
}
```

| Campo | Tipo | Efecto |
|---|---|---|
| `device_video_port` | int | Puerto TCP dentro del iPhone. |
| `local_video_port` | int | Puerto local del PC. |
| `host` | str | Interfaz de escucha. |
| `device_serial` | str/null | UDID; no está en el ejemplo pero el dataclass lo admite. |
| `require_usb` | bool | Solo dispositivos USB. |
| `tunnel_command` | list[str] | Fallback CLI; `{local}`/`{device}` se sustituyen. |
| `esp32_port` | str/null | Puerto serie del ESP32; `null` = autodetectar. |
| `esp32_baud` | int | Baudios. |
| `mouse_sensitivity` | float | Sensibilidad del modo relativo. |
| `scroll_step` | int | Paso de rueda legacy. |
| `max_display_width` | int | Ancho máximo de decodificación; `0` = nativo. |

**Importante:** `Config.load()` usa `config.json` del **directorio de trabajo**. Si se ejecuta el `.exe` con doble clic, normalmente el directorio de trabajo es la carpeta del `.exe`; si se lanza desde otro sitio, puede ignorar la config.

### 13.3. Apéndice C — Protocolo de vídeo (resumen)

```
[1 byte type][4 bytes length big-endian][payload]
```

| Tipo | Payload |
|---:|---|
| `0x01` | H.264 Annex-B access unit. |
| `0x02` | JSON UTF-8: `{"magic":"ISB1","codec":"h264","width":W,"height":H}`. |

- `MAX_PAYLOAD = 16 MiB`.
- SPS/PPS antes de cada keyframe.
- Keyframe cada ~1 s.
- El servidor envía a todos los clientes conectados.
- El PC puede entrar a mitad de stream y esperar al siguiente keyframe.

### 13.4. Apéndice D — Diccionario de errores y mensajes

| Mensaje | Dónde aparece | Significado / acción |
|---|---|---|
| `No package metadata was found for pyimg4` | Arranque del `.exe` | Falta metadata en PyInstaller; rebuild con `--copy-metadata pyimg4`. |
| `No se detecta ningún iPhone. Conéctalo por USB, desbloquéalo y acepta «Confiar en este equipo».` | Túnel | No hay dispositivo visible por usbmux. |
| `No se pudo abrir el puerto local 5000 (¿está ocupado por otro programa?)` | Túnel | Otro proceso usa el puerto. |
| `No puedo hablar con el servicio USB de Apple...` | Túnel | Falta iTunes/Apple Devices o el servicio usbmuxd. |
| `el iPhone no está conectado por USB` | Control USB | `list_devices()` vacío. |
| `Preparando la imagen de desarrollador (solo la 1ª vez)…` | Control USB | DDI no montada; se intenta `auto_mount`. |
| `Teclado USB no disponible: ...` | Control USB | Falló el servicio de teclado; el ratón sigue. |
| `USB interrumpido: ...` | Control USB | Falló el control; se intenta reconectar. |
| `Esperando transmisión en el iPhone…` | Vídeo | El túnel está abierto pero no llega stream. |
| `Conectado. Esperando vídeo…` | Vídeo | Socket conectado, sin frames todavía. |
| `Vídeo WxH (h264)` | Vídeo | Llegó la config. |
| `Vídeo en directo` | Vídeo | Llegó el primer frame. |
| `Sin vídeo` | Ventana | No hay frame que pintar. |
| `Control USB: sin conectar` | UI | Estado inicial. |
| `Control USB: conectado (ratón y teclado)` | UI | `UsbHid` listo. |

### 13.5. Apéndice E — Entorno y datos concretos observados

| Dato | Valor |
|---|---|
| Sistema | Windows 10.0.19045 |
| Python | 3.15.2 |
| PySide6 | 6.12.1 |
| PyAV | 19.0.2 |
| NumPy | 2.5.5 |
| pymobiledevice3 | 11.75.0 |
| pyserial | 3.5 |
| PyInstaller | 6.22.3 |
| pyimg4 | 0.8.9 |
| Serial del iPhone (histórico) | `00008110-0002785A0292801E` |
| usbmuxd | `127.0.0.1:27015` (según el resumen) |
| Puerto de vídeo | 5000 local y 5000 dispositivo |
| `.exe` de entrega | 127.219.397 bytes, 12/12/2026 15:19 |
| IPA de entrega | 42.588 bytes, 11/12/2026 13:50 |
| Firmware ESP32 de entrega | 1.201.968 bytes, 11/12/2026 13:18 |
| Último commit | `8ee75c6`, 12/12/2026 15:00:33 -0500 |

### 13.6. Apéndice F — Inventario de la carpeta de entrega

`C:\Users\Sebastian\Desktop\iPhoneBridge\`:

| Archivo | Tamaño | Fecha | Estado |
|---|---:|---|---|
| `iPhoneBridge.exe` | 127.219.397 B | 12/12 15:19 | **Crashea** por `pyimg4`. |
| `iPhoneBridge-unsigned.ipa` | 42.588 B | 11/12 13:50 | Válido para firmar con GBox. |
| `iPhoneBridge-esp32.bin` | 1.201.968 B | 11/12 13:18 | Firmware del fallback. |
| `GUIA_RAPIDA.txt` | 3.097 B | 12/12 15:16 | Guía USB (la más actualizada). |

### 13.7. Apéndice G — Glosario

| Término | Significado |
|---|---|
| **ReplayKit** | Framework de Apple para capturar pantalla y audio. |
| **Broadcast Upload Extension** | Extensión que recibe los samples de ReplayKit y los procesa. |
| **VideoToolbox** | Framework de codificación/decodificación por hardware. |
| **Annex-B** | Formato de stream H.264 con start codes `00 00 00 01`. |
| **AVCC** | Formato de NAL con longitud prefijada (el que produce VideoToolbox). |
| **SPS/PPS** | Parámetros de secuencia/imagen necesarios para decodificar H.264. |
| **usbmuxd** | Servicio de Apple que multiplexa conexiones sobre USB. |
| **pymobiledevice3** | Librería Python para hablar con dispositivos Apple. |
| **RSD** | Remote Service Discovery; canal de servicios de desarrollo. |
| **DDI** | Developer Disk Image; imagen necesaria para servicios de desarrollo. |
| **IndigoHID** | Servicio CoreDevice para inyectar eventos HID (digitizer/teclado). |
| **Digitizer** | Capa de entrada táctil de iOS. |
| **PyAV** | Bindings de FFmpeg para Python. |
| **PySide6** | Bindings oficiales de Qt para Python. |
| **PyInstaller** | Empaquetador de Python en ejecutables. |
| **onefile** | Modo de PyInstaller que genera un solo `.exe` (se descomprime en temp al arrancar). |
| **IPA** | Paquete de app iOS. |
| **GBox** | Herramienta de firma/instalación de IPA con certificado. |
| **Sideloadly** | Alternativa de firma/instalación con Apple ID. |
| **XcodeGen** | Generador de proyectos Xcode desde YAML. |
| **HID** | Human Interface Device; teclado/ratón. |
| **BLE** | Bluetooth Low Energy. |
| **AssistiveTouch** | Función de accesibilidad de iOS que acepta dispositivos HID. |

### 13.8. Apéndice H — Seguridad y credenciales

- **Token de CircleCI:** se usó un PAT durante la configuración y **debe revocarse**. Su valor literal se omite en este documento por seguridad. Si se necesita, debe generarse uno nuevo con permisos mínimos.
- **Certificado GBox:** es del usuario; no está en el repo. No compartirlo ni incluirlo en documentación.
- **Confianza USB:** el iPhone debe aceptar “Confiar en este equipo”; sin eso, usbmux no funciona.
- **Modo desarrollador:** debe estar activo en el iPhone para los servicios CoreDevice.
- **DDI:** se monta desde la imagen de desarrollo; no es un jailbreak.
- **Sin cifrado en el socket de vídeo:** aceptable porque viaja por USB, pero no exponerlo a la red.
- **El `.exe` no está firmado:** puede generar avisos de SmartScreen.
- **No hay secretos en el repo** según la revisión de archivos; el token se usó fuera del código versionado (en la configuración/CI). Verificar de nuevo antes de publicar.

---

## 14. Confirmación final de la transferencia

### 14.1. Dónde está guardado el documento

- **Ubicación principal:** `C:\Users\Sebastian\Documents\Default Project\iphone-bridge\TRANSFERENCIA_COMPLETA_DEL_PROYECTO.md`
- **Copia para entrega:** `C:\Users\Sebastian\Desktop\iPhoneBridge\TRANSFERENCIA_COMPLETA_DEL_PROYECTO.md`

Ambas copias son idénticas. La de la carpeta de entrega es la que el usuario puede abrir junto al `.exe`, el `.ipa` y el `.bin`.

### 14.2. Cuántas secciones contiene

**14 secciones principales**, más este cierre:

1. Metodología, fuentes y limitaciones históricas.
2. Resumen ejecutivo.
3. Historial completo del proyecto.
4. Análisis técnico completo.
5. Catálogo de funciones.
6. Diseño e interfaz.
7. Historial de desarrollo.
8. Estado actual real: auditoría.
9. Problemas pendientes y limitaciones.
10. Preferencias e instrucciones del usuario.
11. Próximos pasos.
12. Reglas de investigación, contradicciones y trazabilidad.
13. Apéndices (A–H).
14. Confirmación final.

Las **11 áreas solicitadas** están cubiertas: historia (3), técnica (4), funciones (5), diseño (6), desarrollo (7), estado (8), problemas (9), preferencias (10), próximos pasos (11), reglas de investigación (12) y el documento final (este archivo).

### 14.3. Qué fuentes se pudieron revisar

- Resumen serializado de la conversación anterior (no transcripción completa).
- 16 commits de Git, estado del árbol, diff y ramas.
- Todo el código de `pc/` (11 módulos).
- Todo el código de `ios/` (6 archivos Swift + 2 plists + `project.yml`).
- Firmware ESP32 y su README.
- 5 scripts de PowerShell/Bash.
- 3 configuraciones de CI.
- `README.md`, `docs/SETUP.md`, `docs/PROTOCOL.md`, las dos `GUIA_RAPIDA.txt`.
- `iPhoneBridge.spec`, log del build interrumpido, `dist/iPhoneBridge.exe`.
- Carpeta de entrega del Escritorio.
- Versiones de Python y librerías del entorno.

### 14.4. Qué información histórica no estaba disponible

- Transcripciones completas de conversaciones anteriores.
- Fecha exacta del inicio y del primer prototipo.
- Frases literales del usuario sobre el producto (solo la misión actual y el resumen).
- Atribución exacta de cada idea técnica.
- Prototipos/archivos descartados fuera de Git.
- Logs e IDs de ejecuciones de CI.
- Confirmación de que el ESP32 o el teclado USB funcionaron alguna vez de principio a fin.
- Mediciones de latencia instrumentales.
- Algunos motivos detallados de decisiones de diseño.
- Conversaciones en otras herramientas/sesiones.
- El valor literal del token de CircleCI (omitido por seguridad).

### 14.5. Confirmación de que no se modificó el código

**No se ha editado ningún archivo de código del proyecto durante esta misión.**

- No se ha cambiado `pc/`, `ios/`, `firmware/`, `scripts/`, `docs/` ni las configuraciones de CI.
- No se han borrado archivos.
- No se han hecho commits ni push.
- No se ha reconstruido el `.exe`.
- No se han ejecutado pruebas en el iPhone.
- El único archivo nuevo es este documento de transferencia.
- El árbol de trabajo sigue con los cambios que ya existían antes de la misión: `pc/app.py`, `pc/video_receiver.py`, `pc/video_view.py`, `scripts/build_exe.ps1` modificados y `pc/usb_hid.py` sin seguimiento. Este documento aparece como archivo nuevo, no como cambio de código.

**Nota de transparencia:** durante la auditoría se detuvo un proceso de PyInstaller que estaba en curso para no seguir modificando artefactos de build. Eso no cambió el código fuente, pero el build quedó interrumpido y `iPhoneBridge.spec` pudo regenerarse (está ignorado por Git).

### 14.6. Lo que NO se ha hecho (a propósito)

- No se ha arreglado el crash de `pyimg4`.
- No se ha generado un `.exe` nuevo.
- No se ha probado el control USB.
- No se ha actualizado la documentación del repo.
- No se ha revocado el token.
- No se ha hecho commit del trabajo pendiente.
- No se ha modificado el IPA ni el firmware.

### 14.7. Primer paso recomendado para el próximo asistente

1. Leer las secciones 8, 9 y 11 de este documento.
2. Revisar el diff pendiente y hacer commit/backup.
3. Ejecutar el rebuild con `scripts\build_exe.ps1` **sin interrumpirlo**.
4. Validar con `--selftest` y abrir la GUI.
5. Conectar el iPhone y ejecutar la matriz de pruebas de la sección 11.4.
6. Solo después, actualizar la documentación y revocar el token.

**El objetivo no es “escribir más código”, sino convertir el trabajo implementado en algo verificado y entregable.**

---

*Fin del documento de transferencia.*
