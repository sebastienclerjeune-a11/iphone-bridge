from __future__ import annotations

import logging
import sys

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .config import Config
from .input_bridge import Esp32Input
from .logging_setup import install_excepthook, log_path, setup_logging
from .resources import asset_path
from .usb_tunnel import UsbTunnel
from .version import __version__
from .video_receiver import VideoReceiver
from .video_view import VideoView


class MainWindow(QMainWindow):
    usb_status = Signal(str)
    usb_ready = Signal(bool)

    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.input: Esp32Input | None = None
        self.usb = None

        self.setWindowTitle(f"iPhoneBridge {__version__}")
        self.setWindowIcon(QIcon(str(asset_path("iPhoneBridge.png"))))
        self.resize(520, 920)

        self.view = VideoView()
        self.view.set_sensitivity(config.mouse_sensitivity)

        self.status = QLabel("Listo. Pulsa «Iniciar todo».")
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color: #c8c8d0;")

        self.usb_label = QLabel("Control USB: sin conectar")
        self.usb_label.setWordWrap(True)
        self.usb_label.setStyleSheet("color: #8a8a99;")

        self.btn_all = QPushButton("Iniciar todo")
        self.btn_tunnel = QPushButton("Túnel USB")
        self.btn_video = QPushButton("Vídeo")
        self.btn_input = QPushButton("Control USB")
        self.btn_control = QPushButton("Reconectar control")

        self.btn_all.clicked.connect(self.start_all)
        self.btn_tunnel.clicked.connect(self.open_tunnel)
        self.btn_video.clicked.connect(self.connect_video)
        self.btn_input.clicked.connect(self.connect_usb)
        self.btn_control.clicked.connect(self.reconnect_usb)

        grid = QGridLayout()
        grid.addWidget(self.btn_all, 0, 0, 1, 2)
        grid.addWidget(self.btn_tunnel, 1, 0)
        grid.addWidget(self.btn_video, 1, 1)
        grid.addWidget(self.btn_input, 2, 0)
        grid.addWidget(self.btn_control, 2, 1)

        hint = QLabel(
            "Mueve el ratón sobre el vídeo: clic = tocar, arrastrar = deslizar, "
            "rueda = desplazar. El teclado del PC escribe en el iPhone. "
            "Todo va por el cable USB."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #7f7f8c; font-size: 11px;")

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.view, 1)
        layout.addLayout(grid)
        layout.addWidget(self.status)
        layout.addWidget(self.usb_label)
        layout.addWidget(hint)
        self.setCentralWidget(central)

        self.tunnel = UsbTunnel(config)
        self.receiver = VideoReceiver(
            config.host,
            config.local_video_port,
            max_width=config.max_display_width,
        )
        self.receiver.frame_ready.connect(self.view.set_frame)
        self.receiver.status_changed.connect(self.status.setText)
        self.view.control_changed.connect(self.on_control_changed)

        self.usb_status.connect(self.on_usb_status)
        self.usb_ready.connect(self.on_usb_ready)

        # F8 works from anywhere in the window, not only when the video has focus.
        self.f8 = QShortcut(QKeySequence(Qt.Key_F8), self)
        self.f8.activated.connect(self.toggle_relative_control)

    # ---- actions --------------------------------------------------------
    def start_all(self) -> None:
        messages: list[str] = []
        try:
            self.tunnel.start()
            messages.append("Túnel USB abierto")
        except Exception as exc:
            messages.append(f"Túnel: {exc}")

        self.receiver.start()
        messages.append("Buscando vídeo…")

        self.connect_usb()
        messages.append("Conectando control USB…")

        self.status.setText("  ·  ".join(messages))

    def open_tunnel(self) -> None:
        try:
            self.tunnel.start()
            self.status.setText(
                "Túnel USB abierto. Inicia la transmisión en el iPhone."
            )
        except Exception as exc:
            self.status.setText(f"Error de túnel: {exc}")

    def connect_video(self) -> None:
        self.receiver.start()
        self.status.setText(
            "Buscando vídeo… (inicia la transmisión desde la app del iPhone)"
        )

    def connect_usb(self) -> None:
        if self.usb is not None and self.usb.connected:
            return
        if self.usb is None:
            try:
                from .usb_hid import UsbHid
            except Exception as exc:  # noqa: BLE001 - show it instead of crashing
                self.usb_label.setText(f"Control USB no disponible: {exc}")
                return
            self.usb = UsbHid(
                serial=self.config.device_serial,
                on_status=self.usb_status.emit,
                on_ready=self.usb_ready.emit,
            )
        self.view.set_absolute(True)
        self.view.set_input(self.usb)
        self.usb_label.setText("Control USB: conectando…")
        self.usb.start()

    def reconnect_usb(self) -> None:
        if self.usb is not None:
            self.usb.close()
            self.usb = None
        self.connect_usb()

    def connect_input(self) -> None:
        """ESP32 fallback (relative pointer over Bluetooth HID)."""
        if self.input is not None and self.input.connected:
            return
        self.input = Esp32Input(self.config.esp32_port, self.config.esp32_baud)
        self.view.set_absolute(False)
        self.view.set_input(self.input)
        self.status.setText(f"ESP32 conectado en {self.input.port}.")

    def toggle_relative_control(self) -> None:
        if self.view.absolute:
            return
        self.view.toggle_control()

    def on_control_changed(self, enabled: bool) -> None:
        self.btn_control.setText("Salir de control" if enabled else "Reconectar control")

    def on_usb_status(self, message: str) -> None:
        self.usb_label.setText(message)

    def on_usb_ready(self, ready: bool) -> None:
        if ready:
            self.usb_label.setText("Control USB: conectado (ratón y teclado)")
        else:
            self.usb_label.setText("Control USB: sin conexión")

    # ---- lifecycle ------------------------------------------------------
    def closeEvent(self, event) -> None:
        self.receiver.stop()
        self.tunnel.stop()
        if self.usb is not None:
            self.usb.close()
        if self.input is not None:
            self.input.close()
        super().closeEvent(event)


def run() -> int:
    setup_logging()
    install_excepthook()
    logging.getLogger("iphonebridge").info(
        "Starting iPhoneBridge %s (frozen=%s)", __version__, getattr(sys, "frozen", False)
    )
    try:
        app = QApplication(sys.argv)
        app.setApplicationName("iPhoneBridge")
        app.setApplicationDisplayName("iPhoneBridge")
        app.setApplicationVersion(__version__)
        app.setOrganizationName("iPhoneBridge")
        icon = asset_path("iPhoneBridge.png")
        if icon.exists():
            app.setWindowIcon(QIcon(str(icon)))
        config = Config.load()
        window = MainWindow(config)
        window.show()
        return app.exec()
    except Exception:
        _report_startup_error()
        raise


def _report_startup_error() -> None:
    """A windowed .exe has no console: log the traceback and show a dialog."""
    import os
    import tempfile
    import traceback
    from pathlib import Path

    text = traceback.format_exc()
    logging.getLogger("iphonebridge").critical("Startup failed\n%s", text)

    locations: list[Path] = []
    try:
        locations.append(log_path().with_name("iPhoneBridge_error.log"))
    except Exception:
        pass
    try:
        base = (
            Path(sys.executable).parent
            if getattr(sys, "frozen", False)
            else Path.cwd()
        )
        locations.append(base / "iPhoneBridge_error.log")
    except Exception:
        pass
    locations.append(Path(tempfile.gettempdir()) / "iPhoneBridge_error.log")

    for target in locations:
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            break
        except OSError:
            continue

    try:
        from PySide6.QtWidgets import QMessageBox

        QMessageBox.critical(
            None,
            "iPhoneBridge",
            "No se pudo iniciar iPhoneBridge:\n\n"
            + text
            + "\n\nRegistro: "
            + str(locations[0]),
        )
    except Exception:
        pass
