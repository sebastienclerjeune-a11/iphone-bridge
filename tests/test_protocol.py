from __future__ import annotations

import struct

from pc import protocol


def test_pack_header_and_payload():
    payload = b"\x00\x01hello"
    message = protocol.pack(protocol.TYPE_VIDEO, payload)
    assert message[0] == protocol.TYPE_VIDEO
    length = struct.unpack(">I", message[1:5])[0]
    assert length == len(payload)
    assert message[5:] == payload


def test_unpack_header_roundtrip():
    for msg_type, length in [(1, 0), (2, 1234), (2, protocol.MAX_PAYLOAD)]:
        raw = protocol.HEADER.pack(msg_type, length)
        assert protocol.unpack_header(raw) == (msg_type, length)


def test_header_size_is_stable():
    # The Swift FrameServer writes 1 byte type + 4 bytes big-endian length.
    assert protocol.HEADER.size == 5
    assert protocol.MAX_PAYLOAD == 16 * 1024 * 1024
    assert protocol.MAGIC == "ISB1"
