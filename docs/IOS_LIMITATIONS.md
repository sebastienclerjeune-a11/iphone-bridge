# Límites de iOS (sin jailbreak)

iPhoneBridge usa solo APIs públicas. Eso impone límites que ninguna app
legítima puede saltarse. Esta página los explica para que no haya promesas
falsas.

## 1. Control por Wi-Fi: no es posible

iOS no ofrece una API pública para inyectar toques o pulsaciones en **todo
el sistema**. `UIAutomation`, `XCUITest` y `IndigoHID` son mecanismos de
desarrollo que funcionan por USB (o mediante túneles de desarrollo), no un
servicio que una app pueda abrir a la red.

Consecuencias:

- **Wi-Fi = solo vídeo.** El PC lo dice en la propia interfaz.
- **USB = vídeo + control**, usando CoreDevice/IndigoHID.
- Alternativas legítimas: un teclado/ratón Bluetooth HID físico (por
  ejemplo un ESP32, que este repo incluye como respaldo) o un Mac con
  Xcode. No hay atajo por software.

## 2. ReplayKit captura la pantalla, con excepciones

- Captura la pantalla completa aunque cambies de app, siempre que la
  extensión de transmisión siga activa.
- **Contenido protegido por DRM** (Netflix, Disney+, vídeos de alquiler)
  aparece negro: es una decisión de iOS, no un fallo de la app.
- Algunas apps pueden ocultar contenido sensible.
- Si bloqueas el iPhone o se apaga la pantalla, la captura se detiene o se
  ve negro.
- La extensión tiene memoria limitada; el codificador H.264 por hardware y
  el descarte de fotogramas mantienen el uso bajo, pero sesiones muy largas
  dependen del sistema.

## 3. Firma y caducidad

- **Apple ID gratuito (Sideloadly/AltStore):** la app caduca a los **7
  días** y hay que volver a firmarla. La extensión de transmisión también.
- **Certificado de pago (GBox/Apple Developer):** no caduca, pero la
  extensión debe estar firmada con el mismo perfil. Si GBox no firma
  extensiones, «BroadcastExtension» no aparecerá en el selector.
- El código de emparejamiento incluido en el IPA se puede leer con
  herramientas de análisis. No lo reutilices en varios despliegues ni lo
  publiques.

## 4. App Group y secreto por instalación

- Con la capacidad **App Groups** (firma de pago), la app guarda un código
  distinto por instalación y la extensión lo lee del espacio compartido.
- Sin esa capacidad, el código es de compilación (`BuildSecret.swift`). Es
  cómodo para un usuario, pero es el mismo para todos los IPA construidos
  con ese archivo.

## 5. Developer Disk Image y Modo de desarrollador

El control USB depende de servicios de desarrollo del iPhone. Según la
versión de iOS puede requerir:

- **Modo de desarrollador** activado (Ajustes → Privacidad y seguridad).
- **Developer Disk Image** montado por `pymobiledevice3`.
- iPhone desbloqueado y confiado.

No es un fallo de iPhoneBridge: es el mismo requisito que tienen Xcode,
Appium y las herramientas de depuración. El vídeo no lo necesita.

## 6. Audio

Esta versión transmite **solo vídeo**. ReplayKit puede entregar audio de la
app y del micrófono, pero enviarlo con baja latencia y sincronizado es un
trabajo aparte; no se anuncia como disponible.

## 7. Códecs y latencia

- Se usa **H.264** porque VideoToolbox lo codifica por hardware y PyAV lo
  decodifica en todos los PCs modernos.
- No hay «latencia cero»: hay captura, codificación, red/cable,
  decodificación y dibujo. La app mide la latencia real cuando el flujo
  lleva marcas de tiempo y no muestra una cifra inventada cuando no las
  lleva.
- La resolución de pantalla se puede reducir en **Configuración** para
  ganar fluidez; el iPhone sigue capturando a resolución nativa.

## 8. Lo que nunca hará esta app

- Saltarse la confirmación «Confiar en este equipo».
- Capturar DRM.
- Inyectar toques por Wi-Fi o por la nube.
- Pedir la contraseña del Wi-Fi de casa.
- Abrir puertos en el router automáticamente.
