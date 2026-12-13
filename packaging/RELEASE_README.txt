iPhoneBridge - Aplicación para Windows
======================================

Ve la pantalla de un iPhone en tu PC y, por USB, controlarlo con el ratón y
el teclado, sin jailbreak.

Esta carpeta contiene:

  iPhoneBridge.exe        Versión portable (doble clic, no requiere instalar)
  iPhoneBridge-Setup.exe  Instalador con accesos directos y desinstalador
  iPhoneBridge.ico        Icono de la aplicación
  README.txt              Este archivo
  docs\                   Documentación, interfaz, pruebas y cambios
  SHA256SUMS.txt          Huellas SHA-256 de todos los archivos


REQUISITOS
----------
- Windows 10 u 11 de 64 bits.
- Apple Devices (Microsoft Store) o iTunes, para que Windows reconozca el
  iPhone por USB. Sin ese controlador, el túnel USB no puede abrirse.
- iPhone con la app iPhoneBridge instalada y la extensión de transmisión
  activada (se compila desde el repositorio; consulta docs/BUILD.md).
- Para el control USB, según la versión de iOS puede hacer falta el Modo de
  desarrollador y el Developer Disk Image. El vídeo no lo necesita.


USA RÁPIDO (USB)
----------------
1. Conecta el iPhone con un cable USB y pulsa "Confiar en este equipo".
2. Abre iPhoneBridge.exe (o el acceso directo del instalador).
3. En la sección Conexión, elige tu iPhone y pulsa "Conectar por USB".
4. En el iPhone, abre iPhoneBridge y toca el botón de transmisión; elige
   la extensión "BroadcastExtension" y pulsa "Iniciar transmisión".
5. En el PC verás la pantalla. Mueve el ratón sobre el vídeo: clic = tocar,
   arrastrar = deslizar, clic derecho = pulsación larga, rueda = desplazar.
   El teclado del PC escribe en el iPhone.

La ventana se organiza en siete secciones: Inicio, Controles, Vídeo y audio,
Pantalla, Conexión, Rendimiento y Ajustes. Cada botón ejecuta una acción real;
no hay controles decorativos.

Atajos: F8 control relativo, F11 pantalla completa (se envía al iPhone si
estás controlando), Ctrl+F11 pantalla completa siempre, Ctrl+Shift+R liberar
teclas y toque, Ctrl+, Ajustes, Ctrl+Q salir.

La versión portable se puede ejecutar desde una carpeta normal o desde un
pendrive. Si Windows muestra SmartScreen, elige "Más información" >
"Ejecutar de todas formas" (el ejecutable no está firmado con un
certificado comercial).


WI-FI (SOLO VÍDEO, CIFRADO)
---------------------------
1. iPhone y PC en la misma red.
2. Inicia la transmisión en el iPhone: la app muestra un código IB-....
3. En el PC, sección Conexión > Wi-Fi: pulsa "Buscar en la red" o escribe
   la IP, introduce el código y pulsa "Conectar por Wi-Fi".
4. La conexión exige autenticación mutua y el vídeo va cifrado con
   AES-256-GCM.

El control de ratón y teclado NO funciona por Wi-Fi: iOS no permite
inyectar toques del sistema sin jailbreak. Para controlar, usa USB.


INSTALADOR
----------
iPhoneBridge-Setup.exe instala la aplicación para el usuario actual, crea
accesos directos y añade un desinstalador en Configuración > Aplicaciones.


REGISTROS (LOGS)
----------------
Los registros se guardan en:

  %LOCALAPPDATA%\iPhoneBridge\logs\iPhoneBridge.log

Si la aplicación no arranca, también se crea iPhoneBridge_error.log en esa
carpeta (o junto al .exe si la carpeta no es escribible).

La configuración de usuario está en:

  %LOCALAPPDATA%\iPhoneBridge\config.json


SEGURIDAD Y PRIVACIDAD
----------------------
- El vídeo por USB viaja por el cable a través de usbmuxd; no se expone a
  Internet.
- La conexión Wi-Fi exige autenticación y cifrado y no acepta dispositivos
  desconocidos.
- El código de emparejamiento no se envía por la red.
- La app no abre puertos en el router ni usa servidores en la nube.


VERIFICAR LA DESCARGA
---------------------
En PowerShell, dentro de esta carpeta:

  Get-FileHash .\iPhoneBridge.exe -Algorithm SHA256

El resultado debe coincidir con la línea correspondiente de SHA256SUMS.txt.


SOPORTE
-------
Repositorio: https://github.com/sebastienclerjeune-a11/iphone-bridge
Documentación: docs/UI.md, docs/SETUP.md, docs/USB.md, docs/NETWORK.md,
docs/IOS_LIMITATIONS.md, docs/TESTING.md, docs/BUILD.md
