# Protocolo

La descripción completa y actualizada está en:

- [`ARCHITECTURE.md`](ARCHITECTURE.md) — formato de las tramas, protocolo v2
  y marcas de tiempo.
- [`NETWORK.md`](NETWORK.md) — puertos, descubrimiento UDP y handshake
  autenticado.
- [`INPUT.md`](INPUT.md) — órdenes de entrada USB y modo ESP32.

## Resumen

Vídeo (USB 5000 y Wi-Fi 5002), big-endian:

```
[1 byte tipo][4 bytes longitud][payload]
  0x01  H.264 Annex-B (v2: 8 bytes de timestamp Unix ms al principio)
  0x02  JSON de configuración
```

Descubrimiento (UDP 5001):

```json
{"magic":"ISB1","type":"discover","v":1}
{"magic":"ISB1","type":"announce","v":1,"name":"iPhone","port":5002}
```

Wi-Fi: tras el handshake, cada trama va cifrada con AES-256-GCM y un nonce
de contador de 96 bits. Ver `NETWORK.md` para el detalle exacto.
