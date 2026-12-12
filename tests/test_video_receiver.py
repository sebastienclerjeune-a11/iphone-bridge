from __future__ import annotations

import socket
import time

import numpy as np

from pc import protocol
from pc.video_receiver import VideoReceiver


class _StubDecoder:
    def __init__(self):
        self.payloads = []

    def decode(self, data):
        self.payloads.append(data)
        return [np.zeros((4, 4, 4), dtype=np.uint8)]


def test_read_exact_collects_all_bytes():
    left, right = socket.socketpair()
    try:
        right.sendall(b"abcdef")
        assert VideoReceiver._read_exact(left, 6) == b"abcdef"
    finally:
        left.close()
        right.close()


def test_read_exact_returns_none_on_close():
    left, right = socket.socketpair()
    try:
        right.close()
        assert VideoReceiver._read_exact(left, 6) is None
    finally:
        left.close()


def test_read_exact_gives_up_after_idle_timeouts():
    left, right = socket.socketpair()
    try:
        left.settimeout(0.01)
        # Nothing is ever sent: four timeouts must return None, not hang.
        assert VideoReceiver._read_exact(left, 6) is None
    finally:
        left.close()
        right.close()


def test_stream_emits_config_and_frames(qapp):
    receiver = VideoReceiver()
    configs = []
    frames = []
    statuses = []
    receiver.config_received.connect(configs.append)
    receiver.frame_ready.connect(frames.append)
    receiver.status_changed.connect(statuses.append)

    decoder = _StubDecoder()
    left, right = socket.socketpair()
    try:
        payload = b'{"magic": "ISB1", "width": 4, "height": 4, "codec": "h264"}'
        together = protocol.pack(protocol.TYPE_CONFIG, payload) + protocol.pack(
            protocol.TYPE_VIDEO, b"\x00\x00\x00\x01frame"
        )
        right.sendall(together)
        right.shutdown(socket.SHUT_WR)

        got_data = receiver._stream(left, decoder)
    finally:
        left.close()
        right.close()

    assert got_data is True
    assert configs and configs[0]["magic"] == "ISB1"
    assert len(frames) == 1
    assert decoder.payloads == [b"\x00\x00\x00\x01frame"]
    assert any("4×4" in text for text in statuses)


def test_stream_rejects_oversized_payload(qapp):
    receiver = VideoReceiver()
    decoder = _StubDecoder()
    left, right = socket.socketpair()
    try:
        right.sendall(protocol.HEADER.pack(protocol.TYPE_VIDEO, protocol.MAX_PAYLOAD + 1))
        assert receiver._stream(left, decoder) is False
    finally:
        left.close()
        right.close()


def test_stream_keeps_latest_frame(qapp):
    receiver = VideoReceiver()
    decoder = _StubDecoder()
    left, right = socket.socketpair()
    try:
        right.sendall(
            protocol.pack(protocol.TYPE_CONFIG, b'{"magic": "ISB1", "width": 4, "height": 4}')
            + protocol.pack(protocol.TYPE_VIDEO, b"first")
            + protocol.pack(protocol.TYPE_VIDEO, b"second")
        )
        right.shutdown(socket.SHUT_WR)
        receiver._stream(left, decoder)
    finally:
        left.close()
        right.close()

    generation, image = receiver.take_latest()
    assert image is not None
    assert generation == 2
    assert receiver.snapshot()["frames"] == 2


def test_protocol_v2_timestamps_are_stripped_and_measured(qapp):
    receiver = VideoReceiver()
    decoder = _StubDecoder()
    now_ms = int(time.time() * 1000)
    config = (
        b'{"magic": "ISB1", "proto": 2, "serverNowMs": %d, '
        b'"width": 4, "height": 4}' % now_ms
    )
    video = now_ms.to_bytes(8, "big") + b"\x00\x00\x00\x01frame"
    left, right = socket.socketpair()
    try:
        right.sendall(
            protocol.pack(protocol.TYPE_CONFIG, config)
            + protocol.pack(protocol.TYPE_VIDEO, video)
        )
        right.shutdown(socket.SHUT_WR)
        receiver._stream(left, decoder)
    finally:
        left.close()
        right.close()

    assert decoder.payloads == [b"\x00\x00\x00\x01frame"]
    snapshot = receiver.snapshot()
    assert snapshot["frames"] == 1
    assert snapshot["latency_ms"] is not None
    assert snapshot["width"] == 4

