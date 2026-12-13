# Historial de cambios

## 1.2.0 - 2026

### Interfaz nueva

- Ventana rediseñada con navegación lateral y siete secciones reales:
  **Inicio**, **Controles**, **Vídeo y audio**, **Pantalla**, **Conexión**,
  **Rendimiento** y **Ajustes**.
- Identidad original de iPhoneBridge: tema oscuro negro/vino, tipografía
  Segoe UI, tarjetas, bordes suaves e iconos vectoriales dibujados en código.
- Transiciones suaves entre secciones, desactivables desde Ajustes.
- Cabecera con título, subtítulo y estado global de la sesión.
- Resumen permanente del dispositivo y de la conexión en la barra lateral.
- Nuevo icono `.ico`/`.png` con la identidad vino, incluido en el `.exe` y el
  instalador.

### App iOS

- Rediseño SwiftUI con la misma identidad negro/vino: cabecera con marca,
  píldora de estado, tarjetas redondeadas, tipografía del sistema y aparición
  animada.
- Pantalla única con transmisión ReplayKit, código de emparejamiento con
  copiar, estado honesto, pasos de conexión y límites reales de Wi-Fi.
- `RPSystemBroadcastPickerView` nativo, sin sustituir el selector de Apple.
- Icono de app 1024×1024 y nombre visible **iPhoneBridge**.
- Versión `1.2.0` (build `2`) en la app y en `BroadcastExtension`.
- Flujo de GitHub Actions que compila el IPA sin firmar, valida que la
  extensión está embebida e inyecta el código de emparejamiento desde el
  secreto `IPHONEBRIDGE_PAIRING_CODE`, sin publicarlo en Git.

### Capacidades nuevas (reales)

- Modelo comercial y versión de iOS leídos por lockdown, sin valores
  inventados.
- Captura PNG del fotograma actual.
- Ajustar la ventana a la relación de aspecto del vídeo.
- Pantalla completa con F11/Ctrl+F11.
- Botón para liberar teclas y toque retenidos.
- Diagnóstico local de dependencias, icono, configuración y registros.
- Preferencias de apariencia y de puntero guardadas por usuario.
- Reinicio de contadores de rendimiento sin cortar la conexión.

### Correcciones de honestidad y robustez

- **Conectar por USB** permanece deshabilitado hasta que usbmuxd detecta un
  iPhone real.
- El panel Wi-Fi distingue «sin canal», «enlazando» y «cifrado»; ya no dice
  «autenticado» antes de completar el handshake.
- La tarjeta de transporte indica «canal configurado · esperando vídeo» en
  lugar de «canal activo» cuando aún no hay imagen.
- F11 se envía al iPhone mientras se está controlando; Ctrl+F11 controla la
  pantalla completa de Windows.
- Los hilos de dispositivos, información y diagnóstico ya no emiten señales
  después de destruirse la ventana.

### Compatibilidad

- Se conserva el backend de USB, Wi-Fi, HMAC-SHA256, HKDF-SHA256,
  AES-256-GCM, vídeo, entrada, métricas, registros e instalador.
- La API pública usada por las pruebas (`MainWindow`, `SettingsDialog`,
  `log_directory`, controles de conexión, métricas y registro) sigue
  disponible.
- El diálogo de configuración se mantiene por compatibilidad; la ventana
  principal usa la sección **Ajustes**.

## 1.1.0 - 2026

### Interfaz

- Ventana rediseñada: vídeo a la izquierda; pestañas **Conexión**,
  **Rendimiento** y **Registro** a la derecha.
- Gestor de conexión USB con lista de iPhones detectados por usbmuxd y
  actualización automática.
- Panel Wi-Fi con IP/puerto manuales, botón de búsqueda en la red y código de
  emparejamiento.
- Controles de sesión: iniciar todo (USB), detener todo, desconectar control,
  abrir registros y configuración.
- Métricas reales: transporte, resolución, códec, FPS, bitrate, tiempo de
  decodificación, latencia (solo si hay marcas de tiempo), fotogramas,
  descartes y tiempo conectado.
- Registro en vivo con copiar, limpiar y abrir carpeta; nivel de log unificado
  con la consola.
- Diálogo de configuración y menús Archivo/Ayuda; indicador de estado
  (pill) y diálogo de error de arranque.
- Icono, nombre, versión y datos de producto en el `.exe`; sin ventana de
  consola.

### Wi-Fi (nuevo, solo vídeo)

- Descubrimiento UDP en el puerto 5001 con respuesta unicast del iPhone.
- Canal seguro TCP 5002: handshake mutuo HMAC-SHA256, HKDF-SHA256 y
  AES-256-GCM con nonce de contador de 96 bits.
- Rechazo de fotogramas alterados, truncados o reordenados.
- Código de emparejamiento de 16 bytes (base32, `IB-…`) compartido por la
  app y la extensión.
- El puerto USB 5000 sigue siendo independiente y sin cifrar (protegido por
  el cable y la confianza de iOS).
- La interfaz explica que el control sigue necesitando USB.

### Entrada

- Combinaciones atómicas: Ctrl/Alt/Win/Shift con letras, flechas, Tab, etc.
- Mapa completo de Enter, Tab, Esc, Backspace, Supr, Inicio, Fin, RePág,
  AvPág, Insert, flechas y F1–F12.
- Estado de teclas mantenidas, restauración al escribir y `release_all()`.
- Liberación de dedo y teclas al perder el foco, ocultar o cerrar la ventana.
- Repetición de teclas normales mantenidas; las combinaciones no se repiten.
- Corrección: Ctrl+C ya no se envía como Ctrl+Shift+C.

### Vídeo, métricas y robustez

- Decodificación directa de cada access unit (sin esperar al siguiente).
- El receptor conserva solo el último fotograma para evitar acumulación.
- Latencia real de extremo a extremo cuando el iPhone envía marcas de tiempo
  (protocolo v2); no se inventan valores en v1.
- Reintento con espera exponencial; el fallo de autenticación Wi-Fi no entra
  en bucle.
- Decodificador nuevo tras cada reconexión.
- La extensión reenvía la configuración a clientes que llegan tarde.

### iOS

- `Pairing.swift` (normalización y formato del código).
- `Security.swift` (handshake y AES-GCM equivalentes a Python).
- `Discovery.swift` (respuesta UDP).
- `FrameServer.swift` con doble listener USB/Wi-Fi y caché de configuración.
- `SampleHandler.swift` inicia ambos canales, envía configuración v2 y
  marcas de tiempo.
- App con código visible/copiable, aviso de código de ejemplo y guía USB/Wi-Fi.
- `project.yml` incluye `ios/Shared`; ambos `Info.plist` declaran acceso a
  red local.

### Pruebas y empaquetado

- Suite ampliada a protocolo, decodificador, configuración, túnel,
  receptor, métricas, entrada, seguridad, descubrimiento, interfaz y
  hardware opt-in.
- Self-test del `.exe` verifica también `cryptography`, `pc.security` y
  `pc.app`.
- `scripts/generate_ios_secret.ps1` para el código de emparejamiento.
- Documentación completa en `docs/`.
- Versión 1.1.0 en el ejecutable, el instalador y los metadatos.

### Pendiente de verificación con hardware

- Toques, arrastres y combinaciones reales en un iPhone.
- Handshake contra la implementación Swift en un dispositivo.
- Descubrimiento en un router real (broadcast/AP isolation).
- Compilación y firma del IPA en macOS/GBox.
- Instalación/desinstalación en un Windows sin Python (probado con un
  entorno limpio simulado, no con una máquina física).

## 1.0.0 — versión inicial

- Captura ReplayKit → VideoToolbox H.264 → TCP 5000 → usbmux.
- Receptor PyAV y ventana PySide6.
- Control USB absoluto por IndigoHID (ratón, rueda, teclado básico).
- Túnel USB en proceso y respaldo por comando externo.
- Empaquetado `--onefile`, icono, instalador Inno Setup y hashes.
- Corrección del arranque congelado mediante `--copy-metadata pyimg4`.
