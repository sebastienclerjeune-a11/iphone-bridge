from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path


def config_path() -> Path:
    """Writable per-user config location (Program Files is read-only)."""
    override = os.environ.get("IPHONEBRIDGE_CONFIG")
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / "iPhoneBridge" / "config.json"
    return Path("config.json")


@dataclass
class Config:
    """User-tunable settings. Loaded from config.json next to the app."""

    # Port the broadcast extension listens on, inside the iPhone.
    device_video_port: int = 5000
    # Local port on the PC that usbmuxd forwards to the iPhone.
    local_video_port: int = 5000
    host: str = "127.0.0.1"

    # Wi-Fi streaming (video only; control requires USB).
    wifi_host: str = ""
    wifi_port: int = 5002

    # Optional UDID. None = the first iPhone found.
    device_serial: str | None = None
    # Only forward to a device attached over USB (ignore Wi-Fi devices).
    require_usb: bool = True

    # Fallback command if the in-process forwarder is unavailable. {local}
    # and {device} are replaced. pymobiledevice3 is the default; an
    # `ios forward {local} {device}` (go-ios) binary also works.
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

    # Desktop presentation preferences (1.2+).
    ui_animations: bool = True
    show_pointer: bool = True

    @classmethod
    def load(cls, path: str | Path = "config.json") -> "Config":
        p = Path(path)
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            known = set(cls.__dataclass_fields__)
            return cls(**{k: v for k, v in data.items() if k in known})
        return cls()

    @classmethod
    def load_default(cls) -> "Config":
        """Loads the per-user config, importing an old local one if present."""
        target = config_path()
        if target.exists():
            return cls.load(target)
        legacy = Path("config.json")
        if legacy.exists():
            try:
                return cls.load(legacy)
            except (OSError, ValueError):
                pass
        return cls()

    def save(self, path: str | Path | None = None) -> None:
        target = Path(path) if path is not None else config_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
