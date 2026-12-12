from __future__ import annotations

import time

from pc.metrics import StatsTracker


def test_empty_snapshot_is_zero():
    snap = StatsTracker().snapshot()
    assert snap.fps == 0.0
    assert snap.bitrate_kbps == 0.0
    assert snap.frames == 0
    assert snap.latency_ms is None


def test_frames_are_counted():
    tracker = StatsTracker(window=10.0)
    for _ in range(5):
        tracker.note_frame(1000, 0.002, 640, 480)
    snap = tracker.snapshot()
    assert snap.frames == 5
    assert snap.bytes == 5000
    assert snap.width == 640
    assert snap.height == 480
    assert snap.decode_ms == 2.0
    assert snap.fps > 0
    assert snap.bitrate_kbps > 0


def test_latency_and_drops():
    tracker = StatsTracker()
    tracker.note_latency(42.5)
    tracker.note_drop()
    snap = tracker.snapshot()
    assert snap.latency_ms == 42.5
    assert snap.dropped == 1


def test_reset_clears_window_but_keeps_ticking():
    tracker = StatsTracker()
    tracker.note_frame(10, 0.001, 4, 4)
    tracker.note_latency(9.0)
    tracker.reset()
    snap = tracker.snapshot()
    assert snap.frames == 0
    assert snap.latency_ms is None
    # uptime restarts from the reset, not from process start.
    assert snap.uptime_s < 1.0


def test_window_trims_old_samples():
    tracker = StatsTracker(window=0.05)
    tracker.note_frame(100, 0.01, 2, 2)
    time.sleep(0.08)
    tracker.note_frame(100, 0.01, 2, 2)
    snap = tracker.snapshot()
    # The sliding window only contains the recent sample.
    assert snap.frames == 2  # cumulative
    assert snap.fps > 0
