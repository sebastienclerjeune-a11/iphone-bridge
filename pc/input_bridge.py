from __future__ import annotations

import json

import serial
from serial.tools import list_ports


ESP32_HINTS = (
    "esp32",
    "cp210",
    "ch340",
    "ch910",
    "usb serial",
    "usb-serial",
    "silicon labs",
)


class Esp32Input:
    """Sends mouse/keyboard events to the ESP32 over USB serial.

    The ESP32 turns them into Bluetooth HID reports (keyboard + relative mouse),
    which iOS accepts natively via AssistiveTouch.
    """

    def __init__(self, port: str | None = None, baud: int = 115200):
        self.port = port or self._autodetect()
        self._ser = serial.Serial(self.port, baud, timeout=0)

    @property
    def connected(self) -> bool:
        return self._ser is not None and self._ser.is_open

    @staticmethod
    def _autodetect() -> str:
        ports = list(list_ports.comports())
        for p in ports:
            haystack = f"{p.device} {p.description} {p.manufacturer}".lower()
            if any(hint in haystack for hint in ESP32_HINTS):
                return p.device
        if ports:
            return ports[0].device
        raise RuntimeError(
            "No encuentro el ESP32. Conéctalo por USB o fija `esp32_port` "
            "en config.json (p. ej. \"COM5\")."
        )

    def _send(self, message: dict) -> None:
        payload = json.dumps(message, separators=(",", ":")) + "\n"
        self._ser.write(payload.encode("utf-8"))

    def move(self, dx: int, dy: int) -> None:
        if dx or dy:
            self._send({"t": "m", "dx": int(dx), "dy": int(dy)})

    def buttons(self, mask: int) -> None:
        self._send({"t": "b", "b": int(mask)})

    def click(self, mask: int = 1) -> None:
        self._send({"t": "c", "b": int(mask)})

    def scroll(self, amount: int) -> None:
        self._send({"t": "s", "d": int(amount)})

    def type_text(self, text: str) -> None:
        if text:
            self._send({"t": "k", "txt": text})

    def special_key(self, name: str) -> None:
        self._send({"t": "key", "k": name})

    def close(self) -> None:
        if self._ser is not None:
            self._ser.close()
