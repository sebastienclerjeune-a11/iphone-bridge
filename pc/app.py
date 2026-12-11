from __future__ import annotations

import sys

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
from .usb_tunnel import UsbTunnel
from .video_receiver import VideoReceiver
from .video_view import VideoView


class MainWindow(QMainWindow):
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.input: Esp32Input | None = None

        self.setWindowTitle("iPhone → PC Bridge")
        self.resize(520, 920)

        self.view = VideoView()
        self.view.set_sensitivity(config.mouse_sensitivity)

        self.status = QLabel("Listo. Pulsa «Iniciar todo».")
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color: #c8c8d0;")

        self.btn_all = QPushButton("Iniciar todo")
        self.btn_tunnel = QPushButton("Túnel USB")
        self.btn_video = QPushButton("Vídeo")
        self.btn_input = QPushButton("ESP32")
        self.btn_control = QPushButton("Control (F8)")

        self.btn_all.clicked.connect(self.start_all)
        self.btn_tunnel.clicked.connect(self.open_tunnel)
        self.btn_video.clicked.connect(self.connect_video)
        self.btn_input.clicked.connect(self.connect_input)
        self.btn_control.clicked.connect(self.view.toggle_control)

        grid = QGridLayout()
        grid.addWidget(self.btn_all, 0, 0, 1, 2)
        grid.addWidget(self.btn_tunnel, 1, 0)
        grid.addWidget(self.btn_video, 1, 1)
        grid.addWidget(self.btn_input, 2, 0)
        grid.addWidget(self.btn_control, 2, 1)

        hint = QLabel(
            "F8: entrar/salir del modo control. En modo control el cursor del PC "
            "queda oculto y mueve el puntero del iPhone."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #7f7f8c; font-size: 11px;")

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.view, 1)
        layout.addLayout(grid)
        layout.addWidget(self.status)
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

    # ---- actions --------------------------------------------------------
    def start_all(self) -> None:
        self.open_tunnel()
        self.connect_video()
        self.connect_input()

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

    def connect_input(self) -> None:
        try:
            self.input = Esp32Input(self.config.esp32_port, self.config.esp32_baud)
            self.view.set_input(self.input)
            self.status.setText(f"ESP32 conectado en {self.input.port}.")
        except Exception as exc:
            self.status.setText(f"Error del ESP32: {exc}")

    def on_control_changed(self, enabled: bool) -> None:
        self.btn_control.setText("Salir de control (F8)" if enabled else "Control (F8)")

    # ---- lifecycle ------------------------------------------------------
    def closeEvent(self, event) -> None:
        self.receiver.stop()
        self.tunnel.stop()
        if self.input is not None:
            self.input.close()
        super().closeEvent(event)


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("iPhone PC Bridge")
    config = Config.load()
    window = MainWindow(config)
    window.show()
    return app.exec()
