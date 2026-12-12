from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def pytest_collection_modifyitems(config, items):
    """Hardware tests only run when IPHONEBRIDGE_HARDWARE=1 is set."""
    if os.environ.get("IPHONEBRIDGE_HARDWARE") == "1":
        return
    skip = pytest.mark.skip(reason="set IPHONEBRIDGE_HARDWARE=1 to run hardware tests")
    for item in items:
        if "hardware" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app
