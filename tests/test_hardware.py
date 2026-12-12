"""Opt-in tests that need a real iPhone (and, for video, an active broadcast).

They are skipped unless IPHONEBRIDGE_HARDWARE=1:

    $env:IPHONEBRIDGE_HARDWARE = "1"
    .\\.venv\\Scripts\\python.exe -m pytest tests\\test_hardware.py -v

No test here sends touches or keystrokes: they verify detection, the control
channel and the live stream without altering the iPhone's state.
"""

from __future__ import annotations

import asyncio
import socket
import time

import pytest

pytestmark = pytest.mark.hardware


def test_usbmuxd_lists_a_usb_iphone():
    from pymobiledevice3.usbmux import list_devices

    devices = asyncio.run(list_devices())
    assert devices, "No iPhone visible to usbmuxd; connect it by USB and trust the PC"


def test_usb_control_channel_opens():
    from pc.usb_hid import UsbHid

    ready: list[bool] = []
    messages: list[str] = []
    hid = UsbHid(on_status=messages.append, on_ready=ready.append)
    hid.start()
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not hid.connected:
            time.sleep(0.2)
        assert hid.connected, f"IndigoHID did not open: {messages[-1:] or 'no status'}"
        # Releasing all keys on a fresh channel is a no-op and exercises the
        # teardown path without touching the user's screen.
        hid.release_all()
        time.sleep(0.2)
    finally:
        hid.close()


def test_live_video_stream_produces_bytes():
    """Requires the broadcast extension to be running on the iPhone."""
    from pc import protocol

    try:
        sock = socket.create_connection(("127.0.0.1", 5000), timeout=5)
    except OSError as exc:
        pytest.skip(f"USB tunnel not running: {exc}")
    try:
        sock.settimeout(8)
        header = b""
        while len(header) < protocol.HEADER.size:
            chunk = sock.recv(protocol.HEADER.size - len(header))
            if not chunk:
                pytest.skip("Stream closed; start the broadcast on the iPhone")
            header += chunk
        msg_type, length = protocol.unpack_header(header)
        assert msg_type in (protocol.TYPE_CONFIG, protocol.TYPE_VIDEO)
        assert 0 < length <= protocol.MAX_PAYLOAD
    finally:
        sock.close()
