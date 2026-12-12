from __future__ import annotations

import json
import socket
import threading
import time

import numpy as np
import pytest

from pc import protocol
from pc.discovery import discover
from pc.security import (
    SecurityError,
    ServerSession,
    connect_secure,
    format_pairing_code,
    normalize_pairing_code,
    validate_pairing_code,
)
from pc.video_receiver import VideoReceiver

CODE = format_pairing_code(bytes(range(16)))
FRAMES = (
    protocol.pack(
        protocol.TYPE_CONFIG,
        b'{"magic": "ISB1", "width": 4, "height": 4}',
    )
    + protocol.pack(protocol.TYPE_VIDEO, b"\x00\x00\x00\x01first")
    + protocol.pack(protocol.TYPE_VIDEO, b"\x00\x00\x00\x01second")
)


class StubDecoder:
    def decode(self, data):
        return [np.zeros((4, 4, 4), dtype=np.uint8)]


def test_pairing_code_format_and_normalization():
    assert CODE.startswith("IB-")
    assert validate_pairing_code(CODE)
    assert normalize_pairing_code(CODE.lower()) == normalize_pairing_code(CODE)
    assert normalize_pairing_code(" ib xxxx ") == "XXXX"


def test_short_or_invalid_code_is_rejected():
    with pytest.raises(SecurityError):
        connect_secure("127.0.0.1", 1, "1234")


def _server(listener, code, frames, tamper=False):
    conn, _ = listener.accept()
    try:
        session = ServerSession.accept(conn, code)
        for frame in frames:
            encrypted = session.encrypt(frame)
            if tamper:
                encrypted = encrypted[:-1] + bytes([encrypted[-1] ^ 0xFF])
            conn.sendall(encrypted)
        time.sleep(0.1)
    except Exception:
        pass
    finally:
        conn.close()


def _listener():
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    return listener


def test_secure_stream_reaches_receiver(qapp):
    listener = _listener()
    host, port = listener.getsockname()
    thread = threading.Thread(
        target=_server, args=(listener, CODE, [FRAMES]), daemon=True
    )
    thread.start()
    try:
        receiver = VideoReceiver(connector=lambda: connect_secure(host, port, CODE, timeout=3))
        sock = receiver._connect()
        try:
            receiver._stream(sock, StubDecoder())
        finally:
            sock.close()
    finally:
        listener.close()
        thread.join(timeout=3)

    generation, image = receiver.take_latest()
    assert image is not None
    assert generation == 2
    assert receiver.snapshot()["frames"] == 2


def test_secure_socket_survives_timeout_mid_frame():
    """A timeout while half a frame is buffered must not desynchronise it."""
    listener = _listener()
    host, port = listener.getsockname()
    produced = threading.Event()
    resume = threading.Event()

    def server():
        conn, _ = listener.accept()
        try:
            session = ServerSession.accept(conn, CODE)
            frame = session.encrypt(b"partial-frame")
            conn.sendall(frame[:6])
            produced.set()
            resume.wait(3)
            conn.sendall(frame[6:])
            time.sleep(0.1)
        finally:
            conn.close()

    thread = threading.Thread(target=server, daemon=True)
    thread.start()
    try:
        sock = connect_secure(host, port, CODE, timeout=3)
        sock.settimeout(0.15)
        assert produced.wait(2)
        with pytest.raises(socket.timeout):
            sock.recv(32)
        resume.set()
        assert sock.recv(32) == b"partial-frame"
        sock.close()
    finally:
        resume.set()
        listener.close()
        thread.join(timeout=3)


def test_wrong_pairing_code_is_rejected(qapp):
    listener = _listener()
    host, port = listener.getsockname()
    other = format_pairing_code(bytes(reversed(range(16))))
    thread = threading.Thread(
        target=_server, args=(listener, CODE, [FRAMES]), daemon=True
    )
    thread.start()
    try:
        with pytest.raises(SecurityError):
            connect_secure(host, port, other, timeout=3)
    finally:
        listener.close()
        thread.join(timeout=3)


def test_tampered_frame_is_rejected(qapp):
    listener = _listener()
    host, port = listener.getsockname()
    thread = threading.Thread(
        target=_server,
        args=(listener, CODE, [FRAMES[:20]]),
        kwargs={"tamper": True},
        daemon=True,
    )
    thread.start()
    try:
        sock = connect_secure(host, port, CODE, timeout=3)
        receiver = VideoReceiver()
        with pytest.raises(SecurityError):
            receiver._stream(sock, StubDecoder())
        sock.close()
    finally:
        listener.close()
        thread.join(timeout=3)


def _announcer(sock: socket.socket):
    try:
        data, address = sock.recvfrom(2048)
        probe = json.loads(data.decode())
        if probe.get("type") != "discover":
            return
        reply = json.dumps(
            {"magic": "ISB1", "type": "announce", "v": 1, "name": "iPhone Test", "port": 5000}
        ).encode()
        sock.sendto(reply, address)
    finally:
        sock.close()


def test_lan_discovery_reads_announce():
    responder = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    responder.bind(("127.0.0.1", 0))
    port = responder.getsockname()[1]
    thread = threading.Thread(target=_announcer, args=(responder,), daemon=True)
    thread.start()
    devices = discover(timeout=1.5, port=port, broadcast="127.0.0.1")
    thread.join(timeout=2)
    assert len(devices) == 1
    assert devices[0].name == "iPhone Test"
    assert devices[0].port == 5000


def test_lan_discovery_times_out_cleanly():
    assert discover(timeout=0.2, port=59999, broadcast="127.0.0.1") == []
