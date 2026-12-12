# Conexión Wi-Fi (solo vídeo, cifrada)

El modo Wi-Fi permite ver la pantalla sin cable. **No permite controlar** el
iPhone: iOS no ofrece ninguna API pública para inyectar toques del sistema
sin jailbreak. Para ratón y teclado usa USB (ver `docs/USB.md`).

## Puertos

| Puerto | Protocolo | Uso |
|---|---|---|
| UDP 5001 | JSON | Descubrimiento en la red local |
| TCP 5002 | Auth + AES-256-GCM | Flujo de vídeo cifrado |
| TCP 5000 | Binario sin cifrar | USB (usbmuxd), nunca se expone a la red |

El puerto Wi-Fi es distinto del USB a propósito: así el canal cifrado no se
confunde con el túnel del cable y puedes cambiar uno sin romper el otro.

## Cómo conectar

1. iPhone y PC en la **misma red** (mismo router, sin aislamiento de
   clientes/AP isolation).
2. En el iPhone: abre la app, inicia la transmisión. La app muestra un
   código `IB-XXXX-XXXX-…`.
3. En el PC, pestaña **Conexión → Wi-Fi**:
   - pulsa **Buscar en la red** (rellena IP y puerto automáticamente), o
     escribe la IP del iPhone a mano;
   - escribe el código que muestra el iPhone;
   - pulsa **Conectar por Wi-Fi**.
4. El estado pasa por «autenticando», «conectado» y «vídeo en directo».

La primera vez Windows preguntará por el firewall. Permite la aplicación en
**redes privadas**. Si deniegas el permiso, el descubrimiento y/o la conexión
fallarán.

## Descubrimiento

El PC envía un datagrama UDP al puerto 5001:

```json
{"magic":"ISB1","type":"discover","v":1}
```

El iPhone responde en unicast:

```json
{"magic":"ISB1","type":"announce","v":1,"name":"iPhone de Ana","port":5002}
```

- No se envía ningún secreto.
- El iPhone solo responde mientras la extensión de transmisión está activa.
- Si el router bloquea el broadcast, escribe la IP a mano; el resto funciona
  igual.

## Handshake (autenticación mutua)

El código de emparejamiento tiene 16 bytes aleatorios (26 caracteres
base32). Ambos lados lo normalizan (mayúsculas, sin guiones ni prefijo `IB`)
y derivan la misma clave maestra.

```
PC                                   iPhone
 |  hello {nonce_cliente(16 B)}  ----> |
 |  <---- challenge {nonce_servidor(16 B), salt(16 B)}
 |  auth {HMAC(master, "client" + nonces)} ----> |
 |  <---- auth_ok {HMAC(master, "server" + nonces)}
 |  <==== frames AES-256-GCM ===============>
```

Detalles:

- Clave maestra: `SHA-256(código)` → HKDF-SHA256 con `salt` aleatorio del
  iPhone e info `"iPhoneBridge v1 pairing"` → 32 bytes.
- Claves de sesión: HKDF-SHA256 de la maestra, con `salt` = nonce cliente +
  nonce servidor, e info `"iPhoneBridge v1 client->phone"` y
  `"iPhoneBridge v1 phone->client"`.
- Pruebas: HMAC-SHA256 de `"client"`/`"server"` + ambos nonces.
- El PC verifica la prueba del iPhone: un servidor falso no puede hacerse
  pasar por el teléfono.
- Cada dirección usa un contador de 64 bits. Nonce de 96 bits = 4 bytes a
  cero + contador big-endian. El nonce también se usa como dato autenticado
  (AAD).
- Un fotograma alterado, truncado o reordenado falla el tag GCM y se
  descarta; no se dibuja.
- Tras un fallo de autenticación el PC espera 2 s y no entra en un bucle de
  reintentos.

El código **nunca viaja por la red**. Solo se usa para calcular las claves.

## De dónde sale el código

La app y la extensión comparten el código por dos vías:

1. **App Group** `group.com.example.iphonebridge` (necesita la capacidad
   App Groups y firma de pago): permite un código por instalación guardado
   en `UserDefaults`.
2. **BuildSecret.swift**: código generado antes de compilar el IPA con
   `scripts/generate_ios_secret.ps1`. Funciona con firma gratuita, pero el
   código queda dentro del IPA. Trátalo como una contraseña de la red local,
   no como un secreto criptográfico fuerte.

Si el IPA usa el marcador `IB-AAAA-…`, la app lo avisa en pantalla. Genera
uno real antes de distribuir:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\generate_ios_secret.ps1 -Force
```

## Exposición a Internet

- El teléfono **no** abre puertos en el router ni usa un servidor en la nube.
- Solo escucha en la LAN local y solo acepta clientes que demuestren el
  código.
- No conectes el puerto 5002 a Internet (port forwarding). Si necesitas
  acceso remoto, usa una VPN privada (Tailscale/WireGuard) y aun así el
  modo Wi-Fi seguirá siendo solo vídeo.

## Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| «No se encontró ningún iPhone» | AP isolation, firewall, otra subred | Escribe la IP a mano; permite la app en redes privadas |
| «código de emparejamiento incorrecto» | Código mal copiado o IPA con otro BuildSecret | Copia el código exacto que muestra la app |
| Conecta y se corta | Wi-Fi débil o el iPhone suspende la extensión | Acerca el router; mantén la pantalla activa |
| Vídeo negro | Contenido DRM o pantalla bloqueada | Desbloquea; el DRM no se puede capturar |
| Funciona y luego no | El iPhone cambió de IP | Vuelve a buscar o actualiza la IP |
