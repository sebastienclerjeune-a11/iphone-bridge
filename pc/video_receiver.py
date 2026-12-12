from __future__ import annotations

import json
import socket
import threading

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage

from . import protocol
from .decoder import H264Decoder


class VideoReceiver(QObject):
    """Connects to the iPhone stream (through the USB tunnel), decodes video
    on a background thread and emits QImage frames for the UI."""

    frame_ready = Signal(QImage)
    status_changed = Signal(str)
    config_received = Signal(dict)

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5000,
        max_width: int = 900,
        parent=None,
    ):
        super().__init__(parent)
        self.host = host
        self.port = port
        self.max_width = max_width
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, name="video-receiver", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=3)
            self._thread = None

    def _run(self) -> None:
        decoder = H264Decoder(self.max_width or None)
        while not self._stop.is_set():
            self.status_changed.emit("Esperando transmisión en el iPhone…")
            try:
                sock = socket.create_connection((self.host, self.port), timeout=2)
            except OSError:
                self._stop.wait(1.0)
                continue

            sock.settimeout(5)
            self.status_changed.emit("Conectado. Esperando vídeo…")
            got_data = False
            try:
                got_data = self._stream(sock, decoder)
            except OSError:
                pass
            finally:
                try:
                    sock.close()
                except OSError:
                    pass

            # Fresh decoder after a reconnect so stale state doesn't linger.
            decoder = H264Decoder(self.max_width or None)

            # The tunnel accepts the local connection even when the iPhone is
            # not streaming, and then closes it instantly. Without this delay
            # the loop would reconnect thousands of times per second and
            # exhaust Windows' ephemeral ports (breaks usbmuxd and the app).
            self._stop.wait(0.25 if got_data else 2.0)

    def _stream(self, sock: socket.socket, decoder: H264Decoder) -> bool:
        """Decode until the stream ends. Returns True if any data arrived."""
        got_data = False
        announced = False
        while not self._stop.is_set():
            header = self._read_exact(sock, protocol.HEADER.size)
            if header is None:
                return got_data
            msg_type, length = protocol.unpack_header(header)
            if length > protocol.MAX_PAYLOAD:
                return got_data

            payload = self._read_exact(sock, length)
            if payload is None:
                return got_data
            got_data = True

            if msg_type == protocol.TYPE_CONFIG:
                try:
                    info = json.loads(payload.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if info.get("magic") != protocol.MAGIC:
                    continue
                self.config_received.emit(info)
                self.status_changed.emit(
                    f"Vídeo {info.get('width')}×{info.get('height')} "
                    f"({info.get('codec')})"
                )
            elif msg_type == protocol.TYPE_VIDEO:
                for array in decoder.decode(payload):
                    height, width = array.shape[:2]
                    image = QImage(
                        array.tobytes(),
                        width,
                        height,
                        width * 4,
                        QImage.Format_ARGB32,
                    ).copy()
                    self.frame_ready.emit(image)
                    if not announced:
                        announced = True
                        self.status_changed.emit("Vídeo en directo")
        return got_data

    @staticmethod
    def _read_exact(sock: socket.socket, count: int) -> bytes | None:
        chunks = bytearray()
        idle = 0
        while len(chunks) < count:
            try:
                chunk = sock.recv(count - len(chunks))
            except socket.timeout:
                # The socket timeout is 5 s: after ~20 s of silence the stream
                # is dead (screen frozen / broadcast stopped). Reconnect instead
                # of waiting forever with a stuck picture.
                idle += 1
                if idle >= 4:
                    return None
                continue
            if not chunk:
                return None
            idle = 0
            chunks.extend(chunk)
        return bytes(chunks)
