from __future__ import annotations

import json
import socket
import threading
import time
from typing import Callable

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage

from . import protocol
from .decoder import H264Decoder
from .metrics import StatsTracker
from .security import SecurityError


class VideoReceiver(QObject):
    """Connects to the iPhone stream, decodes video on a background thread.

    The newest decoded frame is stored in ``take_latest()`` instead of being
    queued as one Qt signal per frame. A fast iPhone stream must never build a
    backlog of stale frames: if the UI is busy, older frames are simply
    replaced by newer ones. ``frame_ready`` is kept for simple consumers and
    tests, but the main window polls at display refresh with ``take_latest``.
    """

    frame_ready = Signal(QImage)
    status_changed = Signal(str)
    config_received = Signal(dict)
    stats_changed = Signal(dict)

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5000,
        max_width: int = 900,
        connector: Callable[[], socket.socket] | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.host = host
        self.port = port
        self.max_width = max_width
        self._connector = connector
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

        self._latest_lock = threading.Lock()
        self._latest: QImage | None = None
        self._frame_id = 0

        self._stats = StatsTracker()
        self._last_stats = 0.0
        self._proto = 1
        self._clock_offset_ms: float | None = None
        self._connected = False

    # ---- lifecycle ------------------------------------------------------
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

    @property
    def connected(self) -> bool:
        return self._connected

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def reset_stats(self) -> None:
        """Restart the counters without dropping the live connection."""
        self._stats.reset()
        self._last_stats = 0.0
        with self._latest_lock:
            self._latest = None
            self._frame_id += 1
        self.stats_changed.emit(self._stats.snapshot().as_dict())

    def take_latest(self) -> tuple[int, QImage | None]:
        """Return (generation, image). Generation changes only on new frames."""
        with self._latest_lock:
            return self._frame_id, self._latest

    def snapshot(self) -> dict:
        return self._stats.snapshot().as_dict()

    # ---- worker ---------------------------------------------------------
    def _run(self) -> None:
        decoder = H264Decoder(self.max_width or None)
        delay = 0.5
        while not self._stop.is_set():
            self.status_changed.emit("Esperando transmisión en el iPhone…")
            try:
                sock = self._connect()
            except SecurityError as exc:
                self.status_changed.emit(f"Wi-Fi rechazado: {exc}")
                self._stop.wait(2.0)
                continue
            except OSError:
                self._stop.wait(delay)
                delay = min(delay * 1.7, 5.0)
                continue

            self._connected = True
            sock.settimeout(1.5)
            self.status_changed.emit("Conectado. Esperando vídeo…")
            self._stats.reset()
            self._proto = 1
            self._clock_offset_ms = None
            got_data = False
            try:
                got_data = self._stream(sock, decoder)
            except SecurityError as exc:
                self.status_changed.emit(f"Wi-Fi rechazado: {exc}")
                self._connected = False
                try:
                    sock.close()
                except OSError:
                    pass
                self._stop.wait(2.0)
                continue
            except OSError:
                pass
            finally:
                self._connected = False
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
            delay = 0.25 if got_data else min(delay * 1.7, 5.0)
            self._stop.wait(delay)

    def _connect(self) -> socket.socket:
        if self._connector is not None:
            return self._connector()
        return socket.create_connection((self.host, self.port), timeout=3)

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
                self._handle_config(payload)
            elif msg_type == protocol.TYPE_VIDEO:
                if self._handle_video(payload, decoder) and not announced:
                    announced = True
                    self.status_changed.emit("Vídeo en directo")
            self._maybe_emit_stats()
        return got_data

    def _handle_config(self, payload: bytes) -> None:
        try:
            info = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return
        if info.get("magic") != protocol.MAGIC:
            return
        try:
            self._proto = int(info.get("proto", 1))
        except (TypeError, ValueError):
            self._proto = 1
        server_now = info.get("serverNowMs")
        if self._proto >= 2 and isinstance(server_now, (int, float)):
            # Offset includes the one-way network transit of the config
            # message, so latency is accurate to a few milliseconds on LAN.
            self._clock_offset_ms = time.time() * 1000.0 - float(server_now)
        self.config_received.emit(info)
        self.status_changed.emit(
            f"Vídeo {info.get('width')}×{info.get('height')} "
            f"({info.get('codec')})"
        )

    def _handle_video(self, payload: bytes, decoder: H264Decoder) -> bool:
        if self._proto >= 2 and len(payload) >= 8:
            sent_ms = int.from_bytes(payload[:8], "big")
            payload = payload[8:]
            if self._clock_offset_ms is not None:
                latency = time.time() * 1000.0 - sent_ms - self._clock_offset_ms
                self._stats.note_latency(max(0.0, latency))

        started = time.perf_counter()
        arrays = decoder.decode(payload)
        elapsed = time.perf_counter() - started
        if not arrays:
            return False

        first = True
        for array in arrays:
            height, width = array.shape[:2]
            image = QImage(
                array.tobytes(),
                width,
                height,
                width * 4,
                QImage.Format_ARGB32,
            ).copy()
            with self._latest_lock:
                self._latest = image
                self._frame_id += 1
            self._stats.note_frame(
                len(payload) if first else 0,
                elapsed if first else 0.0,
                width,
                height,
            )
            first = False
            self.frame_ready.emit(image)
        return True

    def _maybe_emit_stats(self) -> None:
        now = time.monotonic()
        if now - self._last_stats < 0.5:
            return
        self._last_stats = now
        self.stats_changed.emit(self._stats.snapshot().as_dict())

    @staticmethod
    def _read_exact(sock: socket.socket, count: int) -> bytes | None:
        chunks = bytearray()
        idle = 0
        while len(chunks) < count:
            try:
                chunk = sock.recv(count - len(chunks))
            except socket.timeout:
                # The extension sends frames continuously, even when the
                # screen is static. A few seconds of silence means the
                # broadcast is dead; reconnect instead of freezing forever.
                idle += 1
                if idle >= 3:
                    return None
                continue
            if not chunk:
                return None
            idle = 0
            chunks.extend(chunk)
        return bytes(chunks)
