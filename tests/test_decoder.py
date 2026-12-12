from __future__ import annotations

import numpy as np

from pc.decoder import H264Decoder


def test_empty_input_is_safe():
    decoder = H264Decoder(160)
    assert decoder.decode(b"") == []


def test_garbage_input_does_not_raise():
    decoder = H264Decoder(160)
    assert decoder.decode(b"\x00\x01\x02not-a-real-stream") == []


def test_downscale_produces_bgra_frame():
    """Encode one synthetic frame with PyAV, decode it with a narrower target."""
    from fractions import Fraction

    import av

    source = np.zeros((120, 160, 3), dtype=np.uint8)
    source[:, :, 1] = 200  # green frame so a wrong channel order is visible
    frame = av.VideoFrame.from_ndarray(source, format="rgb24")

    encoder = av.CodecContext.create("libx264", "w")
    encoder.width = 160
    encoder.height = 120
    encoder.pix_fmt = "yuv420p"
    encoder.time_base = Fraction(1, 30)
    encoder.options = {"preset": "ultrafast", "tune": "zerolatency"}

    chunks = []
    for packet in encoder.encode(frame):
        chunks.append(bytes(packet))
    for packet in encoder.encode(None):
        chunks.append(bytes(packet))
    stream = b"".join(chunks)
    assert stream, "libx264 did not produce any data"

    decoder = H264Decoder(80)
    arrays = decoder.decode(stream)
    if not arrays:
        # The H.264 parser holds the final NAL until the next chunk (or EOF).
        # Flushing mirrors what continuous streaming does naturally.
        arrays = decoder.decode(b"")
    assert arrays, "decoder produced no frames"
    last = arrays[-1]
    assert last.ndim == 3
    assert last.shape[2] == 4  # BGRA
    assert last.shape[1] == 80
    assert last.shape[0] == 60
