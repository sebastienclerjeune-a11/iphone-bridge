# Puesta en marcha (paso a paso)

## Requisitos

- Windows 10/11 en la PC.
- iPhone 13 Pro Max con iOS 16+ y **Developer Mode** activo.
- Cable USB **de datos** (muchos cables son solo de carga).
- Una placa **ESP32** (para el control de ratón/teclado).
- Una cuenta **Apple ID** (gratis o de desarrollador).
- Python **3.11+** en la PC (si `pip` no encuentra *wheels* para tu versión,
  usa 3.12/3.13).

---

## Parte A — Compilar e instalar la app en el iPhone (sin Mac)

El código iOS está en `ios/` y se compila con **XcodeGen + xcodebuild** en un
runner macOS de GitHub Actions (o en un Mac). Eso produce un `.ipa` **sin
firmar**; luego lo firmas e instalas en el iPhone.

> **GBox no compila apps**: solo firma e instala IPAs ya compilados. Por eso el
> build en macOS sigue siendo necesario. Lo bueno de tu certificado de pago es
> que **no caduca a los 7 días** (hasta que Apple lo revoque).

1. Crea un repositorio **nuevo y vacío** en GitHub y sube **esta carpeta**
   (`iphone-bridge`) como raíz del repo. El flujo de GitHub solo se ejecuta si
   `.github/workflows/` está en la raíz del repositorio:

   ```powershell
   cd iphone-bridge
   git init
   git add .
   git commit -m "iPhone PC bridge"
   git remote add origin https://github.com/TUUSUARIO/iphone-bridge.git
   git branch -M main
   git push -u origin main
   ```

2. En GitHub: **Actions → Build unsigned IPA → Run workflow**.
3. Cuando termine, descarga el artefacto **`iPhoneBridge-unsigned-ipa`**
   (contiene `iPhoneBridge-unsigned.ipa`).

### Instalar el IPA

**Opción A — GBox (tu caso)**

1. Abre GBox y cárgalo/instálalo con tu certificado de pago.
2. Instala `iPhoneBridge-unsigned.ipa` (GBox lo firma con tu certificado).
3. Abre la app **iPhone Bridge**.

**Opción B — Sideloadly (Apple ID gratis)**

1. Instala [Sideloadly](https://sideloadly.io/) en Windows.
2. Conecta el iPhone por USB, arrastra el `.ipa`, pon tu **Apple ID** y pulsa
   **Start**.
3. En el iPhone: **Ajustes → General → VPN y gestión de dispositivos** →
   confía en tu certificado.
4. Abre **iPhone Bridge**.

> ⚠️ Con Apple ID **gratis** la app caduca a los **7 días**. Con GBox de pago no
> caduca (salvo que Apple revoque el certificado).

> Si algún día tienes un Mac: `bash scripts/build_ipa.sh` genera el mismo `.ipa`.

---

## Parte B — ESP32 (control de ratón/teclado)

Sigue `firmware/esp32_hid/README.md`:

1. Flashea el sketch `esp32_hid.ino` (Arduino IDE + placas ESP32).
2. En el iPhone: **Ajustes → Accesibilidad → Toca → AssistiveTouch** (activar).
3. **AssistiveTouch → Dispositivos → Dispositivos Bluetooth → iPhone Bridge**.
4. Debe aparecer un **cursor** en el iPhone.

---

## Parte C — Cliente de la PC

```powershell
cd iphone-bridge
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r pc\requirements.txt
```

> Si usas Python 3.14/3.15 y `pip` no encuentra *wheels* de PySide6 o PyAV,
> instala Python 3.12/3.13 para este proyecto.

Conecta el iPhone por USB y acepta «Confiar en este equipo».

```powershell
python -m pc.main
```

En la ventana pulsa **Iniciar todo**.

---

## Uso diario

1. iPhone conectado por USB.
2. Abre **iPhone Bridge** en el iPhone.
3. Toca el botón grande → elige **BroadcastExtension** → **Iniciar transmisión**.
4. En la PC verás la pantalla.
5. Pulsa **F8** (o el botón **Control**) para controlar con ratón/teclado.
6. **F8** otra vez para soltar el control y volver a usar el PC normal.

---

## Problemas frecuentes

| Síntoma | Solución |
|---|---|
| No aparece la extensión al pulsar el botón | Suele ser firma/cuenta. Revisa que Sideloadly firmó **app + extensión**; con cuenta gratuita a veces falla → prueba cuenta de desarrollador. |
| El receptor dice «Esperando transmisión…» para siempre | El túnel no está abierto o el iPhone no está transmitiendo. Verifica `pymobiledevice3 usbmux list` con el iPhone conectado. |
| `pymobiledevice3` no detecta el iPhone | Instala los drivers de Apple (iTunes / Apple Devices) y acepta «Confiar». |
| Vídeo entrecortado | Baja el bitrate en `ios/BroadcastExtension/SampleHandler.swift` (parámetro `bitrate`). |
| «No encuentro el ESP32» | Mira el puerto en Administrador de dispositivos y fija `"esp32_port": "COM5"` en `config.json`. |
| El cursor del iPhone no aparece | Vuelve a emparejar el ESP32 en AssistiveTouch → Dispositivos Bluetooth. |
| El iPhone se bloquea y se ve negro | Desactiva el bloqueo automático durante el uso (Ajustes → Pantalla y brillo). |
