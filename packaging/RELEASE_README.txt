iPhoneBridge — Aplicación para Windows
======================================

Transmite la pantalla de un iPhone por USB y permite controlarlo con el
ratón y el teclado del PC, sin jailbreak.

Esta carpeta contiene:

  iPhoneBridge.exe        Versión portable (doble clic, no requiere instalar)
  iPhoneBridge-Setup.exe  Instalador con accesos directos y desinstalador
  README.txt              Este archivo
  SHA256SUMS.txt          Huellas SHA-256 de los archivos

REQUISITOS
----------
- Windows 10 u 11 de 64 bits.
- Apple Devices (Microsoft Store) o iTunes, para que Windows reconozca el
  iPhone por USB. Sin ese controlador, el túnel USB no puede abrirse.
- iPhone con la app iPhoneBridge instalada y la extensión de transmisión
  activada (se compila desde el repositorio; consulta docs/BUILD.md).

USO RÁPIDO (USB)
----------------
1. Conecta el iPhone con un cable USB y pulsa "Confiar en este equipo".
2. Abre iPhoneBridge.exe (o el acceso directo del instalador).
3. Pulsa "Iniciar todo".
4. En el iPhone, abre iPhoneBridge y toca el botón de transmisión; elige
   la extensión "BroadcastExtension" y pulsa "Iniciar transmisión".
5. En el PC verás la pantalla. Mueve el ratón sobre el vídeo: clic = tocar,
   arrastrar = deslizar, rueda = desplazar. El teclado del PC escribe en el
   iPhone. El clic derecho equivale a una pulsación larga.

La versión portable se puede ejecutar desde una carpeta normal o desde un
pendrive. Si Windows muestra SmartScreen, elige "Más información" →
"Ejecutar de todas formas" (el ejecutable no está firmado con un
certificado comercial).

INSTALADOR
----------
iPhoneBridge-Setup.exe instala la aplicación para el usuario actual, crea
accesos directos y añade un desinstalador en Configuración → Aplicaciones.

REGISTROS (LOGS)
----------------
Los registros se guardan en:

  %LOCALAPPDATA%\iPhoneBridge\logs\iPhoneBridge.log

Si la aplicación no arranca, también se crea iPhoneBridge_error.log en esa
carpeta (o junto al .exe si la carpeta no es escribible).

SEGURIDAD Y PRIVACIDAD
----------------------
- El vídeo viaja por el cable USB a través de usbmuxd; no se expone a
  Internet.
- La conexión Wi-Fi, cuando se use, exige autenticación y cifrado y no
  acepta dispositivos desconocidos. Consulta docs/NETWORK.md.

VERIFICAR LA DESCARGA
---------------------
En PowerShell, dentro de esta carpeta:

  Get-FileHash .\iPhoneBridge.exe -Algorithm SHA256

El resultado debe coincidir con la línea correspondiente de SHA256SUMS.txt.

SOPORTE
-------
Repositorio: https://github.com/sebastienclerjeune-a11/iphone-bridge
Documentación: docs/SETUP.md, docs/BUILD.md, docs/TESTING.md
