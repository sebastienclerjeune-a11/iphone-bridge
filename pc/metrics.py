"""Rolling video pipeline measurements.

All values are measured, never simulated. Bytes and frames are counted as they
arrive; decode time is measured around the actual PyAV call. Latency is only
reported when the stream carries timestamps (protocol v2), because guessing it
would be dishonest.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import asdict, dataclass


@dataclass
class Snapshot:
    fps: float = 0.0
    bitrate_kbps: float = 0.0
    frames: int = 0
    bytes: int = 0
    dropped: int = 0
    decode_ms: float = 0.0
    frame_bytes: int = 0
    width: int = 0
    height: int = 0
    latency_ms: float | None = None
    uptime_s: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)


class StatsTracker:
    """Counts frames/bytes over a short sliding window."""

    def __init__(self, window: float = 1.5) -> None:
        self.window = window
        self.started = time.monotonic()
        self.frames = 0
        self.bytes = 0
        self.dropped = 0
        self.width = 0
        self.height = 0
        self._events: deque[tuple[float, int, float]] = deque()
        self._last_payload = 0
        self._last_decode_ms = 0.0
        self._latency_ms: float | None = None

    def reset(self) -> None:
        self.started = time.monotonic()
        self.frames = 0
        self.bytes = 0
        self.dropped = 0
        self.width = 0
        self.height = 0
        self._events.clear()
        self._last_payload = 0
        self._last_decode_ms = 0.0
        self._latency_ms = None

    def note_frame(
        self,
        payload_bytes: int,
        decode_seconds: float,
        width: int = 0,
        height: int = 0,
    ) -> None:
        now = time.monotonic()
        self.frames += 1
        self.bytes += payload_bytes
        self._last_payload = payload_bytes
        self._last_decode_ms = decode_seconds * 1000.0
        if width:
            self.width = width
        if height:
            self.height = height
        self._events.append((now, payload_bytes, decode_seconds))
        self._trim(now)

    def note_drop(self) -> None:
        self.dropped += 1

    def note_latency(self, milliseconds: float | None) -> None:
        self._latency_ms = milliseconds

    def snapshot(self) -> Snapshot:
        now = time.monotonic()
        self._trim(now)
        span = self.window
        if self._events:
            span = max(0.25, now - self._events[0][0])
        count = len(self._events)
        byte_count = sum(event[1] for event in self._events)
        decode_total = sum(event[2] for event in self._events)
        fps = count / span if count else 0.0
        bitrate = (byte_count * 8.0 / span / 1000.0) if count else 0.0
        decode_ms = (decode_total / count * 1000.0) if count else 0.0
        return Snapshot(
            fps=round(fps, 1),
            bitrate_kbps=round(bitrate, 1),
            frames=self.frames,
            bytes=self.bytes,
            dropped=self.dropped,
            decode_ms=round(decode_ms, 2),
            frame_bytes=self._last_payload,
            width=self.width,
            height=self.height,
            latency_ms=(
                None if self._latency_ms is None else round(self._latency_ms, 1)
            ),
            uptime_s=round(now - self.started, 1),
        )

    def _trim(self, now: float) -> None:
        floor = now - self.window
        while self._events and self._events[0][0] < floor:
            self._events.popleft()
