from __future__ import annotations

import json

from pc.config import Config


def test_defaults():
    cfg = Config()
    assert cfg.host == "127.0.0.1"
    assert cfg.device_video_port == 5000
    assert cfg.local_video_port == 5000
    assert cfg.require_usb is True
    assert cfg.max_display_width == 900


def test_load_missing_file_returns_defaults(tmp_path):
    cfg = Config.load(tmp_path / "nope.json")
    assert cfg == Config()


def test_load_ignores_unknown_keys(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps({"local_video_port": 6000, "future_option": True}),
        encoding="utf-8",
    )
    cfg = Config.load(path)
    assert cfg.local_video_port == 6000
    assert not hasattr(cfg, "future_option")


def test_save_load_roundtrip(tmp_path):
    path = tmp_path / "config.json"
    original = Config(local_video_port=6123, device_serial="abc", require_usb=False)
    original.save(path)
    loaded = Config.load(path)
    assert loaded == original
