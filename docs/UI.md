# Interfaz de iPhoneBridge

La versión 1.2.0 sustituye la ventana de pestañas por una aplicación de
escritorio con navegación lateral, siete secciones reales y una identidad
propia. No es un rediseño decorativo: cada control está conectado a la misma
lógica de USB, Wi-Fi, vídeo, entrada, métricas y configuración que ya existía.

## Identidad

- **Nombre:** iPhoneBridge.
- **Tema:** oscuro, con negro casi puro y vino/burdeos como color de marca.
- **Colores principales:** `#08080A` (fondo), `#121218` (superficie),
  `#8C2341` (vino), `#B3325A` (vino claro), `#F5F1F3` (texto).
- **Tipografía:** Segoe UI, la fuente nativa de Windows.
- **Iconos:** vectores dibujados en código (`pc/ui/icons.py`). No se usan
  recursos, logotipos ni código de LyXel; la identidad es original.
- **Logotipo:** marca cuadrada con el puente iPhone ↔ PC, también dibujada en
  código y reutilizada por el icono `.ico`.

## Estructura

```
┌──────────────┬─────────────────────────────────────────────┐
│ iPhoneBridge │ Título de la sección          [estado]      │
│              ├─────────────────────────────────────────────┤
│ Inicio       │                                             │
│ Controles    │   Contenido de la sección (tarjetas)        │
│ Vídeo y audio│                                             │
│ Pantalla     │                                             │
│ Conexión     │                                             │
│ Rendimiento  │                                             │
│ Ajustes      │                                             │
│              │                                             │
│ [resumen]    │                                             │
└──────────────┴─────────────────────────────────────────────┘
```

- Barra lateral fija de 238 px con las siete secciones y un resumen del
  dispositivo.
- Barra superior con título, subtítulo y el estado global de la sesión.
- Cada sección vive en un `QScrollArea` para que el contenido siga siendo
  usable en pantallas pequeñas sin recortes horizontales.
- Tamaño mínimo probado: 1160 × 700. Tamaño inicial: 1280 × 860.
- Transiciones de opacidad de 170 ms, desactivables en **Ajustes →
  Apariencia**. La preferencia se guarda en `config.json`.

## Las siete secciones

### Inicio

- Estado real de USB, control, Wi-Fi y vídeo, con indicadores de color.
- Vista previa del último fotograma decodificado.
- Tarjetas de dispositivo (nombre, modelo, iOS y serie) leídas por lockdown.
- Acciones: iniciar sesión, detener, buscar iPhones y abrir Conexión.

### Controles

- Estado del control USB, del puntero absoluto y del modo relativo.
- Sensibilidad del puntero con valor real aplicado a `VideoView`.
- Explicación de qué hace cada botón del ratón y del teclado.
- Botón **Liberar teclas y toque** para soltar cualquier tecla o dedo
  retenido en el iPhone.
- Recordatorio de que el control exige USB y de que Wi-Fi es solo vídeo.

### Vídeo y audio

- Superficie de vídeo real (`VideoView`), no una imagen simulada.
- Estado de la transmisión, transporte, FPS y latencia medida.
- Ancho de renderizado con botón **Aplicar calidad**; el cambio reinicia el
  decodificador y se guarda.
- Captura PNG del fotograma actual y ajuste de la ventana a la relación de
  aspecto del vídeo.
- Nota honesta: esta versión no transporta audio.

### Pantalla

- Pantalla completa real (F11 sin control activo, Ctrl+F11 siempre).
- Ajustar la ventana al vídeo.
- Mostrar u ocultar el puntero dibujado sobre el vídeo.
- Ancho de renderizado compartido con Vídeo y Ajustes.
- Explicación de qué cambia y qué no cambia (el iPhone sigue capturando a su
  resolución nativa).

### Conexión

- Lista de iPhones detectados por usbmuxd, con actualización automática.
- **Conectar por USB** solo se habilita cuando hay un dispositivo real;
  **Desconectar control** solo cuando el control está activo.
- Modelo y versión de iOS leídos por lockdown.
- Wi-Fi: IP, puerto, código de emparejamiento, búsqueda UDP y conexión.
- La tarjeta de seguridad distingue tres estados reales: sin canal, enlazando
  y cifrado. No muestra «autenticado» antes de completar el handshake.
- Reintento y detención de la sesión.

### Rendimiento

- Métricas contadas a partir de bytes y fotogramas reales: FPS, bitrate,
  decodificación, latencia (solo con marcas de tiempo), fotogramas,
  descartes y tiempo conectado.
- Gráficas de FPS y latencia con el historial de la sesión.
- **Reiniciar contadores** sin cortar la conexión.

### Ajustes

- Puerto local del túnel, ancho de vídeo y sensibilidad.
- Comportamiento del control (solo USB).
- Apariencia: transiciones y puntero.
- Diagnóstico local de dependencias, icono, configuración y registros.
- Registro en vivo con copiar, limpiar y abrir carpeta.
- Versión y enlaces de documentación.

## Estados honestos

La interfaz no inventa conexiones ni métricas:

- Si no hay iPhone, la lista lo dice y el botón USB queda deshabilitado.
- «Detectado · sin control» significa que usbmuxd ve el dispositivo pero el
  canal HID aún no está listo.
- «Esperando vídeo» significa que el receptor está escuchando, no que haya
  imagen.
- La latencia solo aparece cuando el flujo trae marcas de tiempo.
- Wi-Fi muestra «enlazando» durante el handshake y «cifrado» solo después.
- El control por Wi-Fi no se ofrece porque iOS no lo permite sin jailbreak.

## Atajos de teclado

| Atajo | Acción |
|---|---|
| `F8` | Entrar o salir del control relativo (si está disponible). |
| `F11` | Pantalla completa cuando no se está controlando; si se está controlando, se envía al iPhone. |
| `Ctrl+F11` | Pantalla completa siempre. |
| `Ctrl+Shift+R` | Liberar teclas y toque. |
| `Ctrl+,` | Abrir Ajustes. |
| `Ctrl+Q` | Salir. |
| `Esc` | Salir de pantalla completa. |

## App iOS 1.2.0

La app SwiftUI usa la misma identidad que Windows, adaptada a las guías de
iOS. No copia widgets de escritorio: reutiliza paleta, marca, tarjetas y
jerarquía, y mantiene los controles reales del sistema.

### Identidad

- Fondo `#08080A` con degradados vino `#8C2341` / `#B3325A`; superficies
  `#121218` y bordes `#25252E`.
- Texto principal `#F5F1F3`, secundario `#A1969D`; verde `#3FBE92` para lo
  listo, ámbar `#E3A64B` para lo que requiere atención.
- Tipografía del sistema (SF Pro), títulos de 24/16 pt y cuerpos de 13/12 pt.
- Esquinas continuas de 18 pt en tarjetas y 12 pt en bloques internos.
- Icono de app 1024×1024 generado desde la misma marca que el `.ico`.

### Pantalla

Una sola pantalla con desplazamiento vertical y aparición animada:

1. **Cabecera:** marca, nombre, subtítulo y píldora de estado
   (`CONFIGURADO` o `CÓDIGO DE EJEMPLO`).
2. **Transmitir pantalla:** botón nativo `RPSystemBroadcastPickerView` dentro
   de un anillo vino; texto que indica elegir **BroadcastExtension**.
3. **Código de emparejamiento:** código monoespaciado, botón **Copiar** con
   confirmación y explicación de HMAC/HKDF/AES-256-GCM. Si el código es el de
   ejemplo, muestra un aviso ámbar.
4. **Estado:** filas honestas de transmisión, Wi-Fi, vídeo, control y
   seguridad. No simula una sesión activa.
5. **Cómo conectar:** cinco pasos para USB o Wi-Fi.
6. **Modo Wi-Fi:** etiquetas **SOLO VÍDEO** y **SIN NUBE**, y el límite real
   de iOS: el control necesita USB.
7. **Pie:** versión leída de `Info.plist` y recordatorio de que no hay nube ni
   jailbreak.

### Estados honestos en iOS

- La app no afirma que haya una conexión: la transmisión solo empieza cuando
  el usuario la inicia desde el selector del sistema.
- Wi-Fi se describe como solo vídeo; el control por red no se ofrece porque
  iOS no lo permite sin jailbreak.
- El aviso de código de ejemplo aparece solo si `BuildSecret` sigue siendo el
  placeholder; en CI se inyecta un código real sin publicarlo en Git.
- Los datos de versión salen de `Info.plist`, no de valores escritos a mano.

## Separación de responsabilidades

- `pc/ui/theme.py`: paleta, QSS, fuente y `QPalette`.
- `pc/ui/icons.py`: iconos vectoriales y logotipo.
- `pc/ui/widgets.py`: tarjetas, botones, indicadores, métricas y superficie de
  vista previa.
- `pc/ui/pages.py`: composición de las siete secciones y el trabajador de
  diagnóstico.
- `pc/app.py`: orquestación, navegación y conexión de cada acción con la
  lógica existente.
- El backend (`usb_tunnel`, `video_receiver`, `video_view`, `security`,
  `discovery`, `metrics`, `usb_hid`) no se reescribió.

Las páginas nunca hablan directamente con usbmuxd ni con el socket de vídeo;
delegan en métodos de `MainWindow`, que a su vez usan los módulos probados.

## Previsualizaciones

`scripts/preview_ui.py` genera capturas de las siete secciones en
`build/ui-preview-real/` usando la plataforma Qt real. Es una herramienta de
desarrollo y no forma parte del ejecutable distribuido.
