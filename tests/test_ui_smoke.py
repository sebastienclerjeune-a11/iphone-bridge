from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent

from pc.app import MainWindow, SettingsDialog, log_directory
from pc.config import Config
from pc.ui import logo_pixmap, make_pixmap
from pc.video_receiver import VideoReceiver
from pc.video_view import VideoView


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


def test_every_section_is_real_and_navigates(qapp):
    window = MainWindow(Config(ui_animations=False))
    try:
        assert set(window._pages) == set(window.PAGE_INFO)
        assert len(window._nav_buttons) == len(window.PAGE_INFO)
        for key, (title, subtitle) in window.PAGE_INFO.items():
            window.navigate_to(key, animate=False)
            assert window.stack.currentWidget() is window._pages[key]
            assert window.page_title.text() == title
            assert window.page_subtitle.text() == subtitle
            assert window._nav_buttons[key].isChecked()
    finally:
        window.close()


def test_presentation_preferences_reach_the_video_view(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("IPHONEBRIDGE_CONFIG", str(tmp_path / "config.json"))
    config = Config(ui_animations=False)
    window = MainWindow(config)
    try:
        window.set_show_pointer(False, persist=False)
        assert config.show_pointer is False
        assert window.view.pointer_visible is False
        assert window.display_page.pointer.isChecked() is False
        assert window.settings_page.show_pointer.isChecked() is False

        window.set_sensitivity(1.7, persist=False)
        assert config.mouse_sensitivity == 1.7
        assert window.controls_page.slider.value() == 170

        window.set_ui_preferences(animations=True, show_pointer=True)
        assert config.ui_animations is True
        assert window.view.pointer_visible is True
    finally:
        window.close()


def test_navigation_icons_and_logo_are_painted(qapp):
    assert not make_pixmap("home").isNull()
    assert not make_pixmap("settings", size=32).isNull()
    assert not logo_pixmap(48).isNull()


def test_transport_and_control_labels_stay_honest(qapp):
    window = MainWindow(Config(ui_animations=False))
    try:
        hint = window.home_page.connection_card._hint.text()
        assert "sin iniciar" in hint
        assert "esperando" not in hint

        window.home_page.set_transport("USB", running=True)
        assert "escuchando" in window.home_page.connection_card._hint.text()

        window.home_page.set_transport("Wi-Fi", connected=True)
        assert "Canal activo" in window.home_page.connection_card._hint.text()

        window.controls_page.set_state(False, False, False)
        assert window.controls_page.mode_line.detail.text() == "Sin control activo"
        assert window.controls_page.channel_line.detail.text() == "Sin abrir"
    finally:
        window.close()


def test_video_view_f11_requests_fullscreen(qapp):
    view = VideoView()
    fired: list[bool] = []
    view.fullscreen_requested.connect(lambda: fired.append(True))
    event = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key_F11, Qt.KeyboardModifier.NoModifier
    )
    view.keyPressEvent(event)
    assert fired == [True]
    assert event.isAccepted()
    view.close()


def test_video_view_f11_goes_to_device_while_controlling(qapp):
    view = VideoView()

    class FakeInput:
        def __init__(self) -> None:
            self.special: list[str] = []

        def special_key(self, name: str) -> None:
            self.special.append(name)

    fake = FakeInput()
    view.set_input(fake)
    view.set_absolute(True)
    fired: list[bool] = []
    view.fullscreen_requested.connect(lambda: fired.append(True))
    event = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key_F11, Qt.KeyboardModifier.NoModifier
    )
    view.keyPressEvent(event)
    assert fake.special == ["F11"]
    assert fired == []
    view.close()


def test_video_receiver_reset_stats_is_safe_without_connection(qapp):
    receiver = VideoReceiver()
    assert receiver.running is False
    receiver.reset_stats()
    assert receiver.snapshot()["frames"] == 0
    receiver.deleteLater()
