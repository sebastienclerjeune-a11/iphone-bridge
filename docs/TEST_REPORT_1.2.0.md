# Informe de pruebas — iPhoneBridge 1.2.0

Fecha: 13 de diciembre de 2026

## Alcance

Este informe separa lo que se ha ejecutado realmente de lo que no se ha
podido probar. No se declara verificada ninguna función que dependa de un
iPhone físico conectado.

## Entorno

| Elemento | Valor |
|---|---|
| Sistema | Windows 10 22H2 (10.0.19045), 64 bits |
| Python | 3.15.2 |
| PySide6 | 6.12.1 |
| PyAV | 19.0.2 |
| pymobiledevice3 | 11.75.0 |
| cryptography | 51.0.1 |
| PyInstaller | 6.22.3 |
| pytest | 9.2.0 |
| Inno Setup | 6.7.3 |
| CI iOS | GitHub Actions, macOS arm64, Xcode 26.6, SDK iPhoneOS 26.5 |
| iPhone conectado | **No** |

## Pruebas automatizadas

Comando:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
```

Resultado:

```
64 passed, 3 skipped
```

Los 3 tests omitidos son `tests/test_hardware.py`; requieren un iPhone real y
la variable `IPHONEBRIDGE_HARDWARE=1`. No son fallos.

Cobertura relevante para este cambio:

- Construcción de la ventana real y de las siete secciones.
- Navegación por cada sección, título, subtítulo y botón activo.
- Contrato público usado por pruebas anteriores (`MainWindow`,
  `SettingsDialog`, `log_directory`, controles USB/Wi-Fi, métricas y
  registro).
- Preferencias de presentación: sensibilidad, puntero y animaciones.
- Iconos y logotipo dibujados sin recursos externos.
- F11: pantalla completa cuando no se controla; tecla enviada al iPhone
  cuando el control está activo.
- Reinicio de contadores del receptor sin conexión.
- Detección de dispositivos, estado de botones y textos honestos.
- La tarjeta de transporte no anuncia «esperando vídeo» antes de arrancar el
  receptor, y la página de controles no muestra el modo ESP32 sin conexión.
- Seguridad Wi-Fi, protocolo, decodificador, métricas, entrada y túnel USB
  siguen pasando sus suites originales.

## Comprobaciones de interfaz en Windows real

Se ejecutó la aplicación con la plataforma Qt `windows` (no offscreen) y se
midieron las siete páginas a 1280×860 y 1160×700.

Resultado a 1280×860: **ninguna página tiene scroll horizontal**
(`horizontalScrollBar().maximum() == 0`).

Resultado a 1160×700: **ninguna página tiene scroll horizontal**. Las páginas
con más contenido usan scroll vertical, que es el comportamiento previsto:

| Página | Scroll vertical máximo |
|---|---|
| Inicio | 100 px |
| Controles | 130 px |
| Vídeo y audio | 419 px |
| Pantalla | 0 px |
| Conexión | 122 px |
| Rendimiento | 49 px |
| Ajustes | 493 px |

También se generaron capturas reales de las siete secciones en
`build/ui-preview-real/` con `scripts/preview_ui.py`. Las capturas son una
herramienta de desarrollo; no se incluyen en el ejecutable.

## Verificación del ejecutable

Construcción:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -InstallInno
```

Resultado:

- `dist\iPhoneBridge.exe`: 127.317.199 bytes.
- `release\iPhoneBridge-Setup.exe`: 128.131.527 bytes.
- Self-test del `.exe`: **PASS** en las 10 comprobaciones
  (`pymobiledevice3`, `tcp_forwarder`, `pyimg4_metadata`, `decoder`,
  `usb_tunnel`, `usb_hid`, `crypto`, `security`, `app_module`, `assets`).
- Arranque de la GUI desde `dist`: sigue viva tras 8 s y no genera
  `iPhoneBridge_error.log`.
- Metadatos del `.exe` y del instalador: `1.2.0.0` / `1.2.0`.
- Icono vino incluido en el `.exe` y en el instalador.

## Instalación y desinstalación

Se instaló `iPhoneBridge-Setup.exe` de forma silenciosa en una carpeta
temporal, se comprobó el contenido y se ejecutó el `.exe` instalado.

- Instalación: código de salida 0.
- Archivos instalados: `iPhoneBridge.exe`, `iPhoneBridge.ico`, `README.txt`,
  desinstalador.
- Self-test del `.exe` instalado: **PASS**.
- GUI del `.exe` instalado: viva tras 8 s, sin registro de error.
- Metadatos del `.exe` instalado: `1.2.0.0` / `1.2.0`.
- Desinstalación: código de salida 0 y eliminación de los archivos del
  programa.
- En una prueba se mató solo el proceso padre de la GUI y se lanzó el
  desinstalador de inmediato. El `.exe` de PyInstaller arranca un proceso hijo
  que seguía usando el archivo, así que Windows lo mantuvo bloqueado; no es un
  fallo del instalador. Al cerrar el árbol de procesos completo, el
  desinstalador eliminó todos los archivos instalados. El único archivo que
  queda es `selftest.txt`, creado por la propia prueba `--selftest` después de
  instalar, no por el instalador.

## App iOS y IPA

La app iOS se compiló en el flujo **Build unsigned IPA** de GitHub Actions
(ejecución `49078755976`, commit `ec684bc`) con Xcode 26.6 y el SDK
iPhoneOS 26.5. El runner es macOS arm64; Windows no puede compilar Swift/iOS.

Pasos verificados en el registro de CI:

1. `Inject pairing code` inyectó el secreto
   `IPHONEBRIDGE_PAIRING_CODE` en `ios/Shared/BuildSecret.swift` sin imprimir
   su valor.
2. `xcodegen generate` creó el proyecto con la app y la extensión.
3. `xcodebuild -configuration Release -sdk iphoneos` compiló con
   `CODE_SIGNING_ALLOWED=NO`.
4. El script comprobó que `BroadcastExtension.appex` está dentro de la app.
5. El artefacto `iPhoneBridge-unsigned-ipa` se descargó y se eliminó la
   ejecución para no dejar el IPA con el código expuesto en un repositorio
   público.

El primer intento falló porque `Discovery.swift` usaba `Host.current()`, una
API de macOS que no existe en iOS. Se sustituyó por `UIDevice.current.name`
(con respaldo `"iPhone"`) y el segundo intento compiló sin errores.

Metadatos del IPA entregado:

| Campo | Valor |
|---|---|
| Archivo | `iPhoneBridge-1.2.0-unsigned.ipa` |
| Tamaño | 236.562 bytes |
| SHA-256 | `afa6154c1e9aa566dc37a831d9d6bd8bca5a8925aaf88508f116d63ba03dc40d` |
| App | `com.example.iphonebridge` |
| Extensión | `com.example.iphonebridge.broadcast` |
| Nombre visible | `iPhoneBridge` |
| Versión / build | `1.2.0` / `2` |
| Mínimo iOS | `16.0` |
| Plataforma | `iPhoneOS`, arm64, solo iPhone |
| Icono | `AppIcon` compilado en `Assets.car` |
| Firma | Sin firmar (`_CodeSignature` ausente) |

Comprobaciones dentro del IPA:

- `Payload/iPhoneBridge.app` y
  `Payload/iPhoneBridge.app/PlugIns/BroadcastExtension.appex` existen.
- Ambos `Info.plist` declaran versión `1.2.0`, build `2` y mínimo iOS `16.0`.
- `NSExtensionPrincipalClass` es `BroadcastExtension.SampleHandler` y el modo
  es `RPBroadcastProcessModeSampleBuffer`.
- El binario de la app y el de la extensión contienen un código con forma
  `IB-…` válida; el placeholder `IB-AAAA-…` **no** aparece en ninguno.
- El valor del código no se ha impreso en la conversación ni en los registros.

## Huellas SHA-256

`release\SHA256SUMS.txt` se genera al final de la compilación y cubre todos
los archivos de la carpeta, incluida `docs\`. Se comprobó que cada huella
coincide con `Get-FileHash -Algorithm SHA256`.

## Problemas encontrados y corregidos

1. `SettingsPage.width` ocultaba `QWidget.width()` y rompía la inspección de
   layout. Se renombró a `width_spin`.
2. Varias páginas tenían scroll horizontal por etiquetas largas sin ajuste.
   Se activó `wordWrap` y se corrigieron los contenedores.
3. F11 entraba en conflicto con la tecla enviada al iPhone. Ahora F11 se
   envía al dispositivo durante el control y Ctrl+F11 controla la ventana.
4. El panel Wi-Fi afirmaba «autenticado» antes del handshake. Ahora muestra
   «enlazando», «cifrado» o «rechazado» según el estado real.
5. `Conectar por USB` estaba habilitado sin dispositivo. Ahora empieza
   deshabilitado y solo se activa cuando usbmuxd detecta un iPhone.
6. Los hilos de dispositivos, información y diagnóstico podían emitir señales
   después de destruirse la ventana. Se protegieron con `try/except
   RuntimeError`.
7. La tarjeta de transporte decía «esperando vídeo» antes de iniciar el
   receptor. Ahora distingue «sin iniciar», «escuchando» y «canal activo».
8. La página de controles mostraba «Relativo (ESP32)» sin ninguna conexión.
   Ahora muestra «Sin control activo».
9. «Liberar teclas y toque» anunciaba éxito sin control USB. Ahora avisa de
   que no hay control activo y no envía nada.

## No verificado (requiere hardware)

- Instalación y arranque del IPA firmado en un iPhone real.
- Firma con GBox o Sideloadly y conservación de la extensión.
- Selector de ReplayKit, apariencia real de `BroadcastExtension` y captura de
  pantalla en el dispositivo.
- Descubrimiento Wi-Fi real, handshake con la app iOS y recepción de vídeo
  cifrado.
- Control USB real (toques, teclado, F8, liberación de teclas) con un iPhone
  conectado.
- Reconexión tras desenchufar el cable o cambiar de red.
- Rendimiento real de FPS/latencia con una transmisión en vivo.

Estas pruebas están marcadas como hardware y no se deben presentar como
superadas hasta ejecutarlas con un iPhone.
