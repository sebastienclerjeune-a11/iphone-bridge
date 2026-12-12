from __future__ import annotations

from pc.usb_tunnel import _friendly


def test_friendly_usbmux_message():
    text = _friendly(ConnectionRefusedError("connect to 127.0.0.1:27015 refused"))
    assert "servicio USB de Apple" in text


def test_friendly_keeps_unknown_message():
    assert _friendly(RuntimeError("boom")) == "boom"


def test_friendly_falls_back_to_class_name():
    assert _friendly(RuntimeError()) == "RuntimeError"
