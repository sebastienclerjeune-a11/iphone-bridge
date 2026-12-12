from __future__ import annotations

import av
import numpy as np


class H264Decoder:
    """Decodes Annex-B H.264 access units into BGRA numpy frames.

    Each TCP video message is one access unit, so it is fed to the decoder
    directly. The old implementation ran every unit through PyAV's stream
    parser, which holds the final NAL until the next chunk arrives — an extra
    frame of latency. A parser fallback is kept for unusual streams.

    ``max_width`` downscales in the decoder (via swscale) to keep the
    per-frame copies cheap. Decoding a 3.5 MP iPhone frame at 60 fps is a lot
    of memory churn for Python; a smaller display size is visually identical
    in a window and much smoother.
    """

    def __init__(self, max_width: int | None = 900) -> None:
        self._codec = av.CodecContext.create("h264", "r")
        self._max_width = max_width

    def decode(self, data: bytes) -> list[np.ndarray]:
        if not data:
            return []
        frames: list[np.ndarray] = []

        try:
            decoded = self._codec.decode(av.Packet(data))
        except Exception:
            # Some encoders split an access unit differently; fall back to the
            # stream parser, flushing its tail so nothing is held back.
            try:
                packets = list(self._codec.parse(data))
                packets += list(self._codec.parse(b""))
            except Exception:
                return frames
            decoded = []
            for packet in packets:
                try:
                    decoded.extend(self._codec.decode(packet))
                except Exception:
                    continue

        for frame in decoded:
            try:
                frames.append(self._to_array(frame))
            except Exception:
                continue
        return frames

    def _to_array(self, frame: av.VideoFrame) -> np.ndarray:
        if self._max_width and frame.width > self._max_width:
            scale = self._max_width / frame.width
            height = max(2, int(frame.height * scale))
            frame = frame.reformat(
                width=self._max_width, height=height, format="bgra"
            )
            return frame.to_ndarray()
        return frame.to_ndarray(format="bgra")
