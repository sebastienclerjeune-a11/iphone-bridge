"""Wire protocol shared by the iOS broadcast extension and the PC receiver."""

from __future__ import annotations

import struct

TYPE_VIDEO = 0x01
TYPE_CONFIG = 0x02

# [1 byte type][4 bytes big-endian payload length]
HEADER = struct.Struct(">BI")

# A single screen frame is nowhere near this; it's a sanity guard.
MAX_PAYLOAD = 16 * 1024 * 1024

MAGIC = "ISB1"


def pack(msg_type: int, payload: bytes) -> bytes:
    return HEADER.pack(msg_type, len(payload)) + payload


def unpack_header(raw: bytes) -> tuple[int, int]:
    return HEADER.unpack(raw)
