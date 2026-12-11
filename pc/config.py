from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Config:
    """User-tunable settings. Loaded from config.json next to the app."""

    # Port the broadcast extension listens on, inside the iPhone.
    device_video_port: int = 5000
    # Local port on the PC that usbmuxd forwards to the iPhone.
    local_video_port: int = 5000
    host: str = "127.0.0.1"

    # Command used to open the USB tunnel. {local} and {device} are replaced.
    # pymobiledevice3 is the default; `go-ios forward {local} {device}` also works.
    tunnel_command: list[str] = field(
        default_factory=lambda: [
            "pymobiledevice3",
            "usbmux",
            "forward",
            "{local}",
            "{device}",
        ]
    )

    # ESP32 serial port. None = auto-detect.
    esp32_port: str | None = None
    esp32_baud: int = 115200

    # Pointer feel.
    mouse_sensitivity: float = 1.0
    scroll_step: int = 1

    # Video is downscaled in the decoder for smooth display. 0 = native.
    max_display_width: int = 900

    @classmethod
    def load(cls, path: str | Path = "config.json") -> "Config":
        p = Path(path)
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            known = set(cls.__dataclass_fields__)
            return cls(**{k: v for k, v in data.items() if k in known})
        return cls()

    def save(self, path: str | Path = "config.json") -> None:
        Path(path).write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
