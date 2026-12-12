from __future__ import annotations

import asyncio
import logging
import sys
import threading

from PySide6.QtCore import QObject, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .config import Config
from .logging_setup import install_excepthook, log_directory, log_path, setup_logging
from .resources import asset_path
from .security import SecurityError, connect_secure, validate_pairing_code
from .usb_tunnel import UsbTunnel
from .version import __version__
from .video_receiver import VideoReceiver
from .video_view import VideoView

LOG = logging.getLogger("iphonebridge")

PILL_STYLES = {
    "idle": "background:#1f2937;color:#cbd5e1;",
    "busy": "background:#78350f;color:#fde68a;",
    "ok": "background:#064e3b;color:#6ee7b7;",
    "error": "background:#7f1d1d;color:#fecaca;",
}


class DeviceMonitor(QObject):
    """Polls usbmuxd off the UI thread so the device list stays current."""

    changed = Signal(list, str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, name="usb-devices", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.5)
            self._thread = None

    def _run(self) -> None:
        while not self._stop.is_set():
            devices: list[dict] = []
            error = ""
            try:
                from pymobiledevice3.usbmux import list_devices

                for device in asyncio.run(list_devices()):
                    devices.append(
                        {
                            "serial": device.serial,
                            "name": getattr(device, "name", None) or device.serial,
                            "connection": str(
                                getattr(device, "connection_type", "USB")
                            ),
                        }
                    )
            except Exception as exc:  # noqa: BLE001 - shown in the panel
                error = str(exc)
            if self._stop.is_set():
                return
            self.changed.emit(devices, error)
            self._stop.wait(4.0)


class LogEmitter(QObject):
    message = Signal(str)


class QtLogHandler(logging.Handler):
    def __init__(self, emitter: LogEmitter) -> None:
        super().__init__()
        self._emitter = emitter
        self.setFormatter(
            logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s", "%H:%M:%S")
        )

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._emitter.message.emit(self.format(record))
        except Exception:  # noqa: BLE001 - logging must never crash the UI
            pass


class SettingsDialog(QDialog):
    def __init__(self, config: Config, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Configuración")
        self.config = config

        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(config.local_video_port)

        self.width = QSpinBox()
        self.width.setRange(0, 4000)
        self.width.setSingleStep(60)
        self.width.setSpecialValueText("Nativa (más carga)")
        self.width.setValue(config.max_display_width)

        self.sensitivity = QDoubleSpinBox()
        self.sensitivity.setRange(0.2, 3.0)
        self.sensitivity.setSingleStep(0.1)
        self.sensitivity.setValue(config.mouse_sensitivity)

        self.require_usb = QCheckBox("Solo dispositivos conectados por USB")
        self.require_usb.setChecked(config.require_usb)

        form = QFormLayout()
        form.addRow("Puerto local del túnel", self.port)
        form.addRow("Ancho de vídeo", self.width)
        form.addRow("Sensibilidad del puntero", self.sensitivity)
        form.addRow("", self.require_usb)

        note = QLabel(
            "El ancho de vídeo reduce la carga de la CPU. 900 es un buen "
            "equilibrio; 0 usa la resolución nativa del iPhone."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color:#94a3b8;font-size:11px;")

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=self
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(note)
        layout.addWidget(buttons)

    def apply(self) -> None:
        self.config.local_video_port = self.port.value()
        self.config.max_display_width = self.width.value()
        self.config.mouse_sensitivity = self.sensitivity.value()
        self.config.require_usb = self.require_usb.isChecked()


class MainWindow(QMainWindow):
    usb_status = Signal(str)
    usb_ready = Signal(bool)
    wifi_found = Signal(list)

    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.input = None
        self.usb = None
        self.tunnel = UsbTunnel(config)
        self.receiver: VideoReceiver | None = None
        self._receiver_mode = ""
        self._last_frame_id = 0
        self._codec = "—"
        self._monitor = DeviceMonitor(self)
        self._closing = False

        self.setWindowTitle(f"iPhoneBridge {__version__}")
        self.setWindowIcon(QIcon(str(asset_path("iPhoneBridge.png"))))
        self.resize(1180, 800)
        self.setMinimumSize(900, 620)

        self._build_ui()
        self._build_menu()

        self.usb_status.connect(self._on_usb_status)
        self.usb_ready.connect(self._on_usb_ready)
        self.wifi_found.connect(self._on_wifi_devices)

        self._frame_timer = QTimer(self)
        self._frame_timer.setInterval(16)
        self._frame_timer.timeout.connect(self._pump_frame)
        self._frame_timer.start()

        self._monitor.changed.connect(self._on_devices)
        self._monitor.start()

        self._log_emitter = LogEmitter(self)
        self._log_handler = QtLogHandler(self._log_emitter)
        self._log_handler.setLevel(logging.INFO)
        self._log_emitter.message.connect(self._append_log)
        logging.getLogger().addHandler(self._log_handler)

        LOG.info("iPhoneBridge %s iniciado", __version__)
        self._set_pill("Sin conectar", "idle")

        # Start with the USB path ready: tunnel + receiver are passive until
        # the iPhone starts broadcasting.
        self._prepare_usb_receiver()

    # ---- UI -------------------------------------------------------------
    def _build_ui(self) -> None:
        self.view = VideoView()
        self.view.set_sensitivity(self.config.mouse_sensitivity)

        header = QHBoxLayout()
        title = QLabel("iPhoneBridge")
        title.setStyleSheet("font-size:20px;font-weight:700;color:#e2e8f0;")
        subtitle = QLabel("Pantalla y control del iPhone por USB")
        subtitle.setStyleSheet("color:#64748b;font-size:11px;")
        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch(1)
        self.pill = QLabel("Sin conectar")
        self.pill.setAlignment(Qt.AlignCenter)
        self.pill.setMinimumWidth(140)
        self.pill.setStyleSheet(
            "border-radius:9px;padding:4px 10px;font-size:11px;" + PILL_STYLES["idle"]
        )
        header.addWidget(self.pill)

        panel = QTabWidget()
        panel.setMinimumWidth(340)
        panel.setMaximumWidth(460)
        panel.addTab(self._build_connection_tab(), "Conexión")
        panel.addTab(self._build_metrics_tab(), "Rendimiento")
        panel.addTab(self._build_log_tab(), "Registro")

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.view)
        splitter.addWidget(panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        splitter.setSizes([820, 360])

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(12, 10, 12, 8)
        layout.addLayout(header)
        layout.addWidget(splitter, 1)
        self.setCentralWidget(central)

        self.status = QLabel("Listo. Conecta el iPhone por USB y pulsa «Conectar por USB».")
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color:#94a3b8;font-size:11px;")
        self.statusBar().addWidget(self.status, 1)

    def _build_connection_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        usb_box = QGroupBox("USB  ·  recomendado (vídeo + control)")
        usb_layout = QVBoxLayout(usb_box)
        self.usb_combo = QComboBox()
        self.usb_combo.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.usb_combo.addItem("Buscando iPhone…", None)
        self.usb_refresh = QPushButton("Actualizar")
        row = QHBoxLayout()
        row.addWidget(self.usb_combo, 1)
        row.addWidget(self.usb_refresh)
        self.usb_connect = QPushButton("Conectar por USB")
        self.usb_connect.setEnabled(False)
        self.usb_disconnect = QPushButton("Desconectar control")
        self.usb_disconnect.setEnabled(False)
        self.usb_state = QLabel("Sin iPhone detectado.")
        self.usb_state.setWordWrap(True)
        self.usb_state.setStyleSheet("color:#94a3b8;font-size:11px;")
        usb_layout.addLayout(row)
        usb_layout.addWidget(self.usb_connect)
        usb_layout.addWidget(self.usb_disconnect)
        usb_layout.addWidget(self.usb_state)

        wifi_box = QGroupBox("Wi-Fi  ·  vídeo cifrado (el control requiere USB)")
        wifi_layout = QVBoxLayout(wifi_box)
        self.wifi_host = QLineEdit(self.config.wifi_host)
        self.wifi_host.setPlaceholderText("IP del iPhone, p. ej. 192.168.1.50")
        self.wifi_port = QSpinBox()
        self.wifi_port.setRange(1, 65535)
        self.wifi_port.setValue(self.config.wifi_port)
        host_row = QHBoxLayout()
        host_row.addWidget(self.wifi_host, 1)
        host_row.addWidget(QLabel("Puerto"))
        host_row.addWidget(self.wifi_port)

        self.wifi_code = QLineEdit()
        self.wifi_code.setPlaceholderText("Código que muestra el iPhone (IB-…)")
        self.wifi_code.setEchoMode(QLineEdit.Password)

        self.wifi_discovered = QComboBox()
        self.wifi_discovered.setVisible(False)

        self.wifi_scan = QPushButton("Buscar en la red")
        self.wifi_connect = QPushButton("Conectar por Wi-Fi")
        self.wifi_disconnect = QPushButton("Desconectar Wi-Fi")
        self.wifi_disconnect.setEnabled(False)
        self.wifi_state = QLabel("Introduce el código del iPhone.")
        self.wifi_state.setWordWrap(True)
        self.wifi_state.setStyleSheet("color:#94a3b8;font-size:11px;")

        wifi_layout.addLayout(host_row)
        wifi_layout.addWidget(self.wifi_code)
        wifi_layout.addWidget(self.wifi_discovered)
        scan_row = QHBoxLayout()
        scan_row.addWidget(self.wifi_scan)
        scan_row.addWidget(self.wifi_connect)
        wifi_layout.addLayout(scan_row)
        wifi_layout.addWidget(self.wifi_disconnect)
        wifi_layout.addWidget(self.wifi_state)

        session_box = QGroupBox("Sesión")
        session_layout = QVBoxLayout(session_box)
        self.btn_start_all = QPushButton("Iniciar todo (USB)")
        self.btn_start_all.setMinimumHeight(34)
        self.btn_stop_all = QPushButton("Detener todo")
        session_layout.addWidget(self.btn_start_all)
        session_layout.addWidget(self.btn_stop_all)
        self.btn_logs = QPushButton("Abrir carpeta de registros")
        self.btn_settings = QPushButton("Configuración…")
        session_layout.addWidget(self.btn_logs)
        session_layout.addWidget(self.btn_settings)

        layout.addWidget(usb_box)
        layout.addWidget(wifi_box)
        layout.addWidget(session_box)
        layout.addStretch(1)

        self.usb_refresh.clicked.connect(self._refresh_devices)
        self.usb_connect.clicked.connect(self.start_usb_control)
        self.usb_disconnect.clicked.connect(self.stop_usb_control)
        self.wifi_scan.clicked.connect(self.scan_wifi)
        self.wifi_connect.clicked.connect(self.start_wifi)
        self.wifi_disconnect.clicked.connect(self.stop_wifi)
        self.wifi_discovered.currentIndexChanged.connect(self._pick_discovered)
        self.btn_start_all.clicked.connect(self.start_all)
        self.btn_stop_all.clicked.connect(self.stop_all)
        self.btn_logs.clicked.connect(self.open_logs)
        self.btn_settings.clicked.connect(self.open_settings)
        return page

    def _build_metrics_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        box = QGroupBox("Mediciones reales del flujo")
        form = QFormLayout(box)
        self.metric_labels: dict[str, QLabel] = {}

        def add(key: str, caption: str) -> None:
            label = QLabel("—")
            label.setStyleSheet("font-family:Consolas,monospace;color:#e2e8f0;")
            form.addRow(caption + ":", label)
            self.metric_labels[key] = label

        add("transport", "Transporte")
        add("resolution", "Resolución")
        add("codec", "Códec")
        add("fps", "FPS")
        add("bitrate", "Tasa de bits")
        add("decode", "Decodificación")
        add("latency", "Latencia (solo con marca de tiempo)")
        add("frames", "Fotogramas")
        add("dropped", "Descartados")
        add("uptime", "Tiempo conectado")

        note = QLabel(
            "Estas cifras se miden en el PC: bytes y fotogramas recibidos, "
            "tiempo real de PyAV y, si el iPhone envía marcas de tiempo, "
            "latencia de extremo a extremo. No se inventan valores."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color:#94a3b8;font-size:11px;")
        layout.addWidget(box)
        layout.addWidget(note)
        layout.addStretch(1)
        return page

    def _build_log_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(1500)
        self.log_view.setStyleSheet(
            "font-family:Consolas,monospace;font-size:11px;"
            "background:#0b1120;color:#cbd5e1;"
        )
        buttons = QHBoxLayout()
        copy = QPushButton("Copiar")
        clear = QPushButton("Limpiar")
        folder = QPushButton("Abrir carpeta")
        copy.clicked.connect(
            lambda: QApplication.clipboard().setText(self.log_view.toPlainText())
        )
        clear.clicked.connect(self.log_view.clear)
        folder.clicked.connect(self.open_logs)
        buttons.addWidget(copy)
        buttons.addWidget(clear)
        buttons.addWidget(folder)
        layout.addWidget(self.log_view, 1)
        layout.addLayout(buttons)
        return page

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&Archivo")
        settings = QAction("Configuración…", self)
        settings.setShortcut("Ctrl+,")
        settings.triggered.connect(self.open_settings)
        logs = QAction("Abrir carpeta de registros", self)
        logs.triggered.connect(self.open_logs)
        quit_action = QAction("Salir", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(settings)
        file_menu.addAction(logs)
        file_menu.addSeparator()
        file_menu.addAction(quit_action)

        help_menu = self.menuBar().addMenu("A&yuda")
        about = QAction("Acerca de iPhoneBridge", self)
        about.triggered.connect(self.show_about)
        help_menu.addAction(about)

    # ---- device list ----------------------------------------------------
    def _refresh_devices(self) -> None:
        self.usb_refresh.setEnabled(False)
        threading.Thread(
            target=self._scan_once, name="usb-scan", daemon=True
        ).start()
        QTimer.singleShot(1500, lambda: self.usb_refresh.setEnabled(True))

    def _scan_once(self) -> None:
        devices: list[dict] = []
        error = ""
        try:
            from pymobiledevice3.usbmux import list_devices

            for device in asyncio.run(list_devices()):
                devices.append(
                    {
                        "serial": device.serial,
                        "name": getattr(device, "name", None) or device.serial,
                        "connection": str(getattr(device, "connection_type", "USB")),
                    }
                )
        except Exception as exc:  # noqa: BLE001
            error = str(exc)
        self._monitor.changed.emit(devices, error)

    def _on_devices(self, devices: list, error: str) -> None:
        current = self.usb_combo.currentData()
        self.usb_combo.blockSignals(True)
        self.usb_combo.clear()
        for device in devices:
            label = device["name"]
            if device["serial"] != device["name"]:
                label = f"{label}  ({device['serial'][:12]}…)"
            self.usb_combo.addItem(label, device["serial"])
        if not devices:
            self.usb_combo.addItem("Sin iPhone por USB", None)
        self.usb_combo.blockSignals(False)

        if current:
            index = self.usb_combo.findData(current)
            if index >= 0:
                self.usb_combo.setCurrentIndex(index)

        if devices:
            self.usb_combo.setEnabled(True)
            self.usb_connect.setEnabled(self.usb is None or not self.usb.connected)
            self.usb_state.setText(
                f"{len(devices)} iPhone detectado. Pulsa «Conectar por USB»."
            )
            self.usb_state.setStyleSheet("color:#6ee7b7;font-size:11px;")
        else:
            self.usb_combo.setEnabled(False)
            self.usb_connect.setEnabled(False)
            if error:
                self.usb_state.setText(
                    "No se pudo consultar usbmuxd. Instala Apple Devices o "
                    "iTunes y conecta el cable."
                )
            else:
                self.usb_state.setText("Sin iPhone detectado por USB.")
            self.usb_state.setStyleSheet("color:#fca5a5;font-size:11px;")

    def _selected_serial(self) -> str | None:
        return self.usb_combo.currentData()

    # ---- receiver management -------------------------------------------
    def _prepare_usb_receiver(self) -> None:
        receiver = VideoReceiver(
            self.config.host,
            self.config.local_video_port,
            max_width=self.config.max_display_width,
        )
        self._adopt_receiver(receiver, "USB")

    def _adopt_receiver(self, receiver: VideoReceiver, mode: str) -> None:
        if self.receiver is receiver:
            return
        if self.receiver is not None:
            self.receiver.stop()
            self.receiver.deleteLater()
        self.receiver = receiver
        self._receiver_mode = mode
        self._last_frame_id = 0
        receiver.status_changed.connect(self._on_status)
        receiver.stats_changed.connect(self._update_stats)
        receiver.config_received.connect(self._on_config)
        self.metric_labels["transport"].setText(mode)
        self._update_stats(receiver.snapshot())

    def _pump_frame(self) -> None:
        if self.receiver is None:
            return
        frame_id, image = self.receiver.take_latest()
        if image is not None and frame_id != self._last_frame_id:
            self._last_frame_id = frame_id
            self.view.set_frame(image)

    # ---- USB ------------------------------------------------------------
    def start_all(self) -> None:
        self.start_usb_control()
        self._prepare_usb_receiver()
        if self.receiver is not None:
            self.receiver.start()
        self.tunnel.start()
        self._status("Iniciando túnel USB, vídeo y control…")

    def start_usb_control(self) -> None:
        if self.usb is not None and self.usb.connected:
            return
        if self.usb is None:
            try:
                from .usb_hid import UsbHid
            except Exception as exc:  # noqa: BLE001
                self._usb_error(f"Control USB no disponible: {exc}")
                return
            self.usb = UsbHid(
                serial=self._selected_serial() or self.config.device_serial,
                on_status=self.usb_status.emit,
                on_ready=self.usb_ready.emit,
            )
        self.view.set_absolute(True)
        self.view.set_input(self.usb)
        self.usb_state.setText("Conectando control USB…")
        self.usb_state.setStyleSheet("color:#fde68a;font-size:11px;")
        self.usb.start()
        self._status("Control USB: conectando…")
        self._set_pill("Conectando…", "busy")

    def stop_usb_control(self) -> None:
        if self.usb is not None:
            self.usb.close()
            self.usb = None
        self.view.set_input(None)
        self.usb_disconnect.setEnabled(False)
        self.usb_connect.setEnabled(self._selected_serial() is not None)
        self.usb_state.setText("Control USB desconectado.")
        self.usb_state.setStyleSheet("color:#94a3b8;font-size:11px;")
        self._set_pill("Sin conectar", "idle")

    def _usb_error(self, message: str) -> None:
        LOG.error(message)
        self.usb_state.setText(message)
        self.usb_state.setStyleSheet("color:#fca5a5;font-size:11px;")
        self._set_pill("Error USB", "error")

    # ---- Wi-Fi ----------------------------------------------------------
    def scan_wifi(self) -> None:
        self.wifi_scan.setEnabled(False)
        self.wifi_state.setText("Buscando iPhones en la red local…")
        self.wifi_state.setStyleSheet("color:#fde68a;font-size:11px;")
        threading.Thread(target=self._scan_wifi, name="wifi-scan", daemon=True).start()

    def _scan_wifi(self) -> None:
        from .discovery import discover

        try:
            devices = discover(timeout=2.0)
        except Exception as exc:  # noqa: BLE001
            devices = []
            LOG.warning("Descubrimiento Wi-Fi falló: %s", exc)
        # Hop back to the UI thread with a queued signal.
        self.wifi_found.emit(devices)

    def _on_wifi_devices(self, devices: list) -> None:
        self.wifi_scan.setEnabled(True)
        self.wifi_discovered.blockSignals(True)
        self.wifi_discovered.clear()
        for device in devices:
            self.wifi_discovered.addItem(device.label(), device)
        self.wifi_discovered.blockSignals(False)
        self.wifi_discovered.setVisible(bool(devices))
        if devices:
            self.wifi_state.setText(
                f"{len(devices)} iPhone encontrado. Elige uno y escribe el código."
            )
            self.wifi_state.setStyleSheet("color:#6ee7b7;font-size:11px;")
            self._pick_discovered(0)
        else:
            self.wifi_state.setText(
                "No se encontró ningún iPhone. Escribe la IP a mano o activa "
                "la transmisión Wi-Fi en la app del iPhone."
            )
            self.wifi_state.setStyleSheet("color:#fca5a5;font-size:11px;")

    def _pick_discovered(self, index: int) -> None:
        device = self.wifi_discovered.itemData(index)
        if device is not None:
            self.wifi_host.setText(device.host)
            self.wifi_port.setValue(device.port)

    def start_wifi(self) -> None:
        host = self.wifi_host.text().strip()
        if not host:
            QMessageBox.warning(
                self, "Wi-Fi", "Escribe la IP del iPhone o usa «Buscar en la red»."
            )
            return
        code = self.wifi_code.text().strip()
        if not validate_pairing_code(code):
            QMessageBox.warning(
                self,
                "Wi-Fi",
                "Escribe el código de emparejamiento que muestra la app del "
                "iPhone (empieza por IB-).",
            )
            return

        port = self.wifi_port.value()
        self.config.wifi_host = host
        self.config.wifi_port = port
        try:
            self.config.save()
        except OSError as exc:
            LOG.warning("No se pudo guardar la configuración: %s", exc)

        receiver = VideoReceiver(
            host=host,
            port=port,
            max_width=self.config.max_display_width,
            connector=lambda: connect_secure(host, port, code),
        )
        self._adopt_receiver(receiver, "Wi-Fi cifrado")
        receiver.start()
        self.wifi_connect.setEnabled(False)
        self.wifi_disconnect.setEnabled(True)
        self.wifi_state.setText("Wi-Fi: autenticando y conectando…")
        self.wifi_state.setStyleSheet("color:#fde68a;font-size:11px;")
        self._set_pill("Wi-Fi conectando…", "busy")
        self._status("Wi-Fi: handshake autenticado con el iPhone…")

    def stop_wifi(self) -> None:
        if self._receiver_mode.startswith("Wi-Fi"):
            self._prepare_usb_receiver()
        self.wifi_connect.setEnabled(True)
        self.wifi_disconnect.setEnabled(False)
        self.wifi_state.setText("Wi-Fi desconectado.")
        self.wifi_state.setStyleSheet("color:#94a3b8;font-size:11px;")
        self._set_pill("Sin conectar", "idle")

    # ---- session --------------------------------------------------------
    def stop_all(self) -> None:
        self.stop_wifi()
        if self.receiver is not None:
            self.receiver.stop()
        self.tunnel.stop()
        self.stop_usb_control()
        self._status("Todo detenido.")

    # ---- status / metrics ----------------------------------------------
    def _status(self, message: str) -> None:
        self.status.setText(message)
        LOG.info(message)

    def _on_status(self, message: str) -> None:
        self.status.setText(message)
        LOG.info(message)
        lowered = message.lower()
        if "error" in lowered or "rechaz" in lowered or "fall" in lowered:
            self._set_pill("Error", "error")
        elif "conectado" in lowered or "directo" in lowered or "listo" in lowered:
            self._set_pill("Conectado", "ok")
        elif "esperando" in lowered or "buscando" in lowered or "conectando" in lowered:
            self._set_pill("Conectando…", "busy")

    def _on_config(self, info: dict) -> None:
        self._codec = str(info.get("codec") or "H.264")
        self.metric_labels["codec"].setText(self._codec)
        width = info.get("width")
        height = info.get("height")
        if width and height:
            self.metric_labels["resolution"].setText(f"{width} × {height}")
        LOG.info(
            "Configuración del iPhone: %s×%s %s (protocolo v%s)",
            width,
            height,
            self._codec,
            info.get("proto", 1),
        )

    def _update_stats(self, stats: dict) -> None:
        self.metric_labels["fps"].setText(f"{stats.get('fps', 0):.1f} fps")
        bitrate = float(stats.get("bitrate_kbps", 0.0))
        if bitrate >= 1000:
            self.metric_labels["bitrate"].setText(f"{bitrate / 1000:.2f} Mbps")
        else:
            self.metric_labels["bitrate"].setText(f"{bitrate:.0f} kbps")
        self.metric_labels["decode"].setText(f"{stats.get('decode_ms', 0):.2f} ms")
        latency = stats.get("latency_ms")
        self.metric_labels["latency"].setText(
            "— (sin marca de tiempo)" if latency is None else f"{latency:.1f} ms"
        )
        self.metric_labels["frames"].setText(str(stats.get("frames", 0)))
        self.metric_labels["dropped"].setText(str(stats.get("dropped", 0)))
        uptime = float(stats.get("uptime_s", 0.0))
        self.metric_labels["uptime"].setText(
            f"{int(uptime // 60)} min {int(uptime % 60)} s"
        )
        width = stats.get("width") or 0
        height = stats.get("height") or 0
        if width and height:
            self.metric_labels["resolution"].setText(f"{width} × {height}")

    def _on_usb_status(self, message: str) -> None:
        self.usb_state.setText(message)
        self.usb_state.setStyleSheet("color:#fde68a;font-size:11px;")
        LOG.info("USB: %s", message)

    def _on_usb_ready(self, ready: bool) -> None:
        if ready:
            self.usb_state.setText("Control USB conectado: ratón y teclado listos.")
            self.usb_state.setStyleSheet("color:#6ee7b7;font-size:11px;")
            self.usb_disconnect.setEnabled(True)
            self.usb_connect.setEnabled(False)
            self._set_pill("USB conectado", "ok")
        else:
            self.usb_state.setText("Control USB: sin conexión.")
            self.usb_state.setStyleSheet("color:#fca5a5;font-size:11px;")
            self.usb_disconnect.setEnabled(False)
            self.usb_connect.setEnabled(self._selected_serial() is not None)
            self._set_pill("USB sin conexión", "error")

    def _set_pill(self, text: str, kind: str) -> None:
        self.pill.setText(text)
        self.pill.setStyleSheet(
            "border-radius:9px;padding:4px 10px;font-size:11px;"
            + PILL_STYLES.get(kind, PILL_STYLES["idle"])
        )

    # ---- settings / logs ------------------------------------------------
    def open_settings(self) -> None:
        dialog = SettingsDialog(self.config, self)
        if dialog.exec() == QDialog.Accepted:
            dialog.apply()
            self.view.set_sensitivity(self.config.mouse_sensitivity)
            try:
                self.config.save()
                self._status(
                    "Configuración guardada. Reinicia la conexión para aplicar "
                    "el puerto y el tamaño de vídeo."
                )
            except OSError as exc:
                QMessageBox.warning(
                    self, "Configuración", f"No se pudo guardar: {exc}"
                )

    def open_logs(self) -> None:
        directory = log_directory()
        try:
            directory.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory)))

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            "Acerca de iPhoneBridge",
            f"<h3>iPhoneBridge {__version__}</h3>"
            "<p>Pantalla y control de un iPhone desde Windows, sin jailbreak.</p>"
            "<p>Vídeo por USB mediante ReplayKit + VideoToolbox, decodificado con "
            "PyAV. Control absoluto por el canal CoreDevice del iPhone.</p>"
            "<p style='color:#64748b'>Registro: "
            f"{log_path()}</p>",
        )

    def _append_log(self, message: str) -> None:
        self.log_view.appendPlainText(message)

    # ---- lifecycle ------------------------------------------------------
    def closeEvent(self, event) -> None:
        if self._closing:
            super().closeEvent(event)
            return
        self._closing = True
        self._frame_timer.stop()
        self._monitor.stop()
        self.view.release_inputs()
        if self.receiver is not None:
            self.receiver.stop()
        self.tunnel.stop()
        if self.usb is not None:
            self.usb.close()
        if self.input is not None:
            self.input.close()
        logging.getLogger().removeHandler(self._log_handler)
        LOG.info("iPhoneBridge cerrado")
        super().closeEvent(event)


def run() -> int:
    setup_logging()
    install_excepthook()
    LOG.info(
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
        config = Config.load_default()
        window = MainWindow(config)
        window.show()
        return app.exec()
    except Exception:
        _report_startup_error()
        raise


def _report_startup_error() -> None:
    """A windowed .exe has no console: log the traceback and show a dialog."""
    import sys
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
