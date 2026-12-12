from __future__ import annotations

import logging

from pc.app import MainWindow, SettingsDialog, log_directory
from pc.config import Config


def test_main_window_builds_all_real_controls(qapp):
    window = MainWindow(Config())
    try:
        assert window.receiver is not None
        assert window.windowTitle().startswith("iPhoneBridge")
        assert window.usb_combo.count() >= 1
        assert window.usb_connect.text() == "Conectar por USB"
        assert window.wifi_connect.text() == "Conectar por Wi-Fi"
        assert set(window.metric_labels) >= {
            "transport",
            "fps",
            "bitrate",
            "decode",
            "latency",
            "frames",
            "resolution",
        }
        assert window.metric_labels["transport"].text() == "USB"
        assert window.log_view.isReadOnly()
    finally:
        window.close()


def test_device_monitor_updates_list(qapp):
    window = MainWindow(Config())
    try:
        devices = [
            {"serial": "00008110-0002785A0292801E", "name": "iPhone", "connection": "USB"}
        ]
        window._on_devices(devices, "")
        assert window.usb_combo.count() == 1
        assert window.usb_combo.currentData() == devices[0]["serial"]
        assert window.usb_connect.isEnabled()

        window._on_devices([], "usbmuxd no disponible")
        assert window.usb_combo.currentData() is None
        assert not window.usb_connect.isEnabled()
        assert "usbmuxd" in window.usb_state.text()
    finally:
        window.close()


def test_settings_dialog_applies_values(qapp, tmp_path):
    config = Config()
    dialog = SettingsDialog(config)
    dialog.port.setValue(6200)
    dialog.width.setValue(720)
    dialog.sensitivity.setValue(1.4)
    dialog.apply()
    assert config.local_video_port == 6200
    assert config.max_display_width == 720
    assert config.mouse_sensitivity == 1.4
    target = tmp_path / "config.json"
    config.save(target)
    loaded = Config.load(target)
    assert loaded.local_video_port == 6200
    dialog.close()


def test_log_directory_is_per_user():
    path = str(log_directory())
    assert "iPhoneBridge" in path
    assert "logs" in path
