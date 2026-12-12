# Ratón y teclado

El control se envía por el canal **CoreDevice/IndigoHID** del iPhone (USB).
No requiere jailbreak, pero puede necesitar el Developer Disk Image; ver
`docs/USB.md`.

## Ratón

| Acción en el PC | Qué hace en el iPhone |
|---|---|
| Mover el ratón sobre el vídeo | Mueve un puntero visible (el cursor es el dedo) |
| Clic izquierdo | Tocar en ese punto |
| Mantener y arrastrar | Deslizar con el dedo |
| Clic derecho | Pulsación larga (menú contextual) |
| Rueda | Desplazar el contenido (arriba/abajo) |

El puntero se dibuja sobre el vídeo para que sepas dónde vas a tocar. Si
arrastras fuera de la imagen, el dedo se queda en el borde en lugar de
soltarse de golpe.

La sensibilidad del puntero relativo (modo ESP32) se ajusta en
**Configuración**. El modo USB es absoluto: no hay aceleración que ajustar.

## Teclado

- Letras, números y símbolos se escriben en el campo activo del iPhone.
- Se admiten acentos y `ñ/¿/¡` mediante una aproximación ASCII (`n`, `?`,
  `!`), porque el mapa HID del dispositivo es US. Los emoji y alfabetos no
  latinos pueden no escribirse.
- **Enter, Tab, Esc, Backspace, Supr, Inicio, Fin, RePág, AvPág, Insert y
  flechas** se envían como teclas reales.
- **F1–F12** se envían como teclas de función.
- **Mantener una tecla** (por ejemplo Backspace) repite, como en un teclado
  normal. Las combinaciones con Ctrl/Alt/Windows son atómicas: se envían una
  vez, no en bucle.
- Mayúsculas y símbolos que necesitan Shift se construyen correctamente.

## Combinaciones

Se soportan combinaciones reales, no caracteres de control:

| Combinación | Se envía como |
|---|---|
| Ctrl+C / Ctrl+V / Ctrl+X | `CTRL` + la letra sin Shift |
| Ctrl+Shift+Z | `CTRL` + `SHIFT` + `Z` |
| Alt+Tab | `ALT` + `TAB` |
| Windows/Cmd+algo | `GUI` + la tecla |
| Shift+Tab | `SHIFT` + `TAB` |
| Ctrl++ | `CTRL` + `SHIFT` + `+` |

Una combinación se envía en **un solo informe HID**: modifier y tecla llegan
juntos, que es lo que iOS espera. Después se restaura el estado de las teclas
que el usuario tuviera pulsadas.

## Seguridad anti-teclas-atascadas

Un modificador atascado en el iPhone es muy molesto (todo se escribe en
mayúsculas o se interpreta como atajo). iPhoneBridge lo evita así:

- Las combinaciones son atómicas y terminan con un informe vacío.
- Se recuerda el conjunto de teclas mantenidas (`key_down`/`key_up`).
- Al escribir o pulsar una tecla se **restaura** el conjunto mantenido en
  lugar de soltarlo.
- Al perder el foco la ventana, ocultarla, cerrarla o desconectar el control,
  se llama a `release_all()` y se levanta cualquier dedo que estuviera
  pulsado (`touch_up`).
- El cierre del canal USB suelta las teclas antes de cerrar la sesión de
  teclado.

## Modo ESP32 (respaldo)

Si no se puede usar el control USB, el firmware `firmware/esp32_hid/`
convierte un ESP32 en teclado/ratón Bluetooth HID. En ese modo:

- **F8** activa/desactiva el control relativo (el cursor del PC se oculta y
  se recentra).
- Los botones del ratón se envían como máscara (izquierdo/derecho/central) y
  se liberan al salir del modo.
- La rueda usa el mismo `scroll()` que el modo USB.

El modo ESP32 es más lento y no tiene la precisión absoluta del modo USB, por
eso es solo un respaldo.

## Qué no se puede

- Inyectar toques **por Wi-Fi**: ver `docs/IOS_LIMITATIONS.md`.
- Escribir emoji o alfabetos no latinos con el teclado HID US.
- Simular el botón lateral o gestos del sistema que iOS reserva.
