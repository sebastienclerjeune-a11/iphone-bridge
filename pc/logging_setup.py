"""Application logging.

Logs live in %LOCALAPPDATA%\\iPhoneBridge\\logs so they remain writable when
the portable .exe is placed in Program Files or another read-only folder.
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path

APP_NAME = "iPhoneBridge"
LOG_FILE = "iPhoneBridge.log"


def log_directory() -> Path:
    override = os.environ.get("IPHONEBRIDGE_LOG_DIR")
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / APP_NAME / "logs"
    return Path(tempfile.gettempdir()) / APP_NAME / "logs"


def log_path() -> Path:
    return log_directory() / LOG_FILE


def setup_logging(level: int = logging.INFO) -> Path:
    directory = log_directory()
    path = directory / LOG_FILE
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError:
        directory = Path(tempfile.gettempdir())
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / LOG_FILE

    root = logging.getLogger()
    root.setLevel(level)

    # Avoid duplicate handlers when run() is called more than once (tests).
    for handler in list(root.handlers):
        if getattr(handler, "_iphonebridge", False):
            return path

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    try:
        file_handler = RotatingFileHandler(
            path, maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        file_handler._iphonebridge = True  # type: ignore[attr-defined]
        root.addHandler(file_handler)
    except OSError:
        pass

    if not getattr(sys, "frozen", False):
        console = logging.StreamHandler()
        console.setFormatter(formatter)
        console._iphonebridge = True  # type: ignore[attr-defined]
        root.addHandler(console)

    return path


def install_excepthook() -> None:
    """Log unhandled exceptions instead of losing them in a windowed .exe."""
    previous = sys.excepthook

    def hook(exc_type, exc_value, exc_tb):
        logging.getLogger("iphonebridge").critical(
            "Unhandled exception", exc_info=(exc_type, exc_value, exc_tb)
        )
        try:
            previous(exc_type, exc_value, exc_tb)
        except Exception:
            pass

    sys.excepthook = hook
