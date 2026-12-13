import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, ".")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from pc.app import MainWindow
from pc.config import Config
from pc.ui import apply_theme


def main() -> int:
    app = QApplication([])
    apply_theme(app)
    config = Config(ui_animations=False, show_pointer=True)
    window = MainWindow(config)
    window.resize(1280, 900)
    window.show()
    app.processEvents()
    out = os.path.join("build", "ui-preview")
    os.makedirs(out, exist_ok=True)
    for key in ("home", "controls", "video", "display", "connection", "performance", "settings"):
        window.navigate_to(key, animate=False)
        for _ in range(3):
            app.processEvents()
        window.grab().save(os.path.join(out, f"{key}.png"), "PNG")
    window.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
