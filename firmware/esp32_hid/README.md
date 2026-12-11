# Firmware ESP32 HID

Convierte la placa en un **teclado + ratón Bluetooth** que el iPhone acepta
nativamente (sin jailbreak). La PC le manda eventos por USB serial y el ESP32
los reenvía por BLE HID.

## 1. Material

- Una placa **ESP32** (cualquier Dev Module con Bluetooth). ~$5.
- Cable USB para flashear y para conectarla a la PC.

## 2. Instalar en Arduino IDE

1. Instala el **Arduino IDE 2.x** y el soporte de placas ESP32
   (Boards Manager → busca `esp32` de Espressif).
2. Library Manager → instala:
   - **ESP32-BLE-Combo** (de **blackketter**) — incluye teclado y ratón.
     Autor alternativo: `T-vK` (ESP32-BLE-Keyboard + ESP32-BLE-Mouse).
   - **ArduinoJson** (sirve la 6.x o la 7.x; el sketch soporta ambas).
3. Abre `esp32_hid.ino`, selecciona tu placa y el puerto, y sube el sketch.

## 3. Emparejar con el iPhone (una sola vez)

1. En el iPhone: **Ajustes → Accesibilidad → Toca → AssistiveTouch** (actívalo).
2. Dentro de AssistiveTouch: **Dispositivos → Dispositivos Bluetooth**.
3. Enciende el ESP32 (por USB, conectado a la PC).
4. Elige **iPhone Bridge** en la lista.
5. Aparecerá un **cursor de puntero** en la pantalla del iPhone.

> Si no aparece: desenchufa/enchufa el ESP32, o bórralo de "Dispositivos
> Bluetooth" y vuelve a emparejar.

## 4. Notas

- El ratón BLE es **relativo** (mueve el puntero, no salta a coordenadas).
- El texto se envía como ASCII; los acentos/ñ/emoji pueden no escribirse. Para
  esos casos usa el teclado en pantalla del iPhone.
- El LED integrado parpadea mientras no hay conexión y queda fijo al conectar.
- Si tu placa es **ESP32-S3/C3 con USB nativo** (no un chip CP210x/CH340), activa
  en Arduino IDE `USB CDC On Boot → Enabled`, o el puerto serie no aparecerá en
  la PC.

## Protocolo serial

JSON por línea a **115200** baudios. Ver `docs/PROTOCOL.md`.
