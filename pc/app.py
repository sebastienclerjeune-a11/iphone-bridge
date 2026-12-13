from __future__ import annotations

import asyncio
import logging
import sys
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve,
    QObject,
    QPropertyAnimation,
    QStandardPaths,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import QAction, QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .config import Config
from .logging_setup import install_excepthook, log_directory, log_path, setup_logging
from .resources import asset_path
from .security import SecurityError, connect_secure, validate_pairing_code
from .ui import (
    ConnectionPage,
    ControlsPage,
    DisplayPage,
    HomePage,
    NavButton,
    Palette,
    PerformancePage,
    SettingsPage,
    StatusPill,
    SummaryCard,
    VideoPage,
    apply_theme,
    logo_pixmap,
)
from .usb_tunnel import UsbTunnel
from .version import __version__
from .video_receiver import VideoReceiver
from .video_view import VideoView

LOG = logging.getLogger("iphonebridge")

# Marketing names for identifiers reported by lockdown's ``ProductType``.
# Unknown identifiers are shown verbatim instead of guessing.
IPHONE_MODELS = {
    "iPhone8,1": "iPhone 6s",
    "iPhone8,2": "iPhone 6s Plus",
    "iPhone8,4": "iPhone SE (1ª gen.)",
    "iPhone9,1": "iPhone 7",
    "iPhone9,3": "iPhone 7 Plus",
    "iPhone10,1": "iPhone 8",
    "iPhone10,2": "iPhone 8 Plus",
    "iPhone10,3": "iPhone X",
    "iPhone10,4": "iPhone 8",
    "iPhone10,5": "iPhone 8 Plus",
    "iPhone10,6": "iPhone X",
    "iPhone11,2": "iPhone XS",
    "iPhone11,4": "iPhone XS Max",
    "iPhone11,6": "iPhone XS Max",
    "iPhone11,8": "iPhone XR",
    "iPhone12,1": "iPhone 11",
    "iPhone12,3": "iPhone 11 Pro",
    "iPhone12,5": "iPhone 11 Pro Max",
    "iPhone12,8": "iPhone SE (2ª gen.)",
    "iPhone13,1": "iPhone 12 mini",
    "iPhone13,2": "iPhone 12",
    "iPhone13,3": "iPhone 12 Pro",
    "iPhone13,4": "iPhone 12 Pro Max",
    "iPhone14,2": "iPhone 13 Pro",
    "iPhone14,3": "iPhone 13 Pro Max",
    "iPhone14,4": "iPhone 13 mini",
    "iPhone14,5": "iPhone 13",
    "iPhone14,6": "iPhone SE (3ª gen.)",
    "iPhone14,7": "iPhone 14",
    "iPhone14,8": "iPhone 14 Plus",
    "iPhone15,2": "iPhone 14 Pro",
    "iPhone15,3": "iPhone 14 Pro Max",
    "iPhone15,4": "iPhone 15",
    "iPhone15,5": "iPhone 15 Plus",
    "iPhone16,1": "iPhone 15 Pro",
    "iPhone16,2": "iPhone 15 Pro Max",
    "iPhone17,1": "iPhone 16 Pro",
    "iPhone17,2": "iPhone 16 Pro Max",
    "iPhone17,3": "iPhone 16",
    "iPhone17,4": "iPhone 16 Plus",
    "iPhone17,5": "iPhone 16e",
    "iPhone18,1": "iPhone 17 Pro",
    "iPhone18,2": "iPhone 17 Pro Max",
    "iPhone18,3": "iPhone 17",
}


def model_name(identifier: str) -> str:
    return IPHONE_MODELS.get(identifier, identifier or "")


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
            try:
                self.changed.emit(devices, error)
            except RuntimeError:
                # The window was destroyed while usbmuxd was being queried.
                return
            self._stop.wait(4.0)


class DeviceInfoWorker(QObject):
    """Reads the real model/iOS version through lockdown, off the UI thread."""

    info = Signal(dict)

    def request(self, serial: str) -> None:
        threading.Thread(
            target=self._run,
            args=(serial,),
            name="device-info",
            daemon=True,
        ).start()

    def _run(self, serial: str) -> None:
        data = {"serial": serial}
        try:
            from pymobiledevice3.lockdown import create_using_usbmux

            async def read() -> dict:
                client = await create_using_usbmux(
                    serial=serial,
                    autopair=False,
                    connection_type="USB",
                )
                try:
                    values = await client.get_value()
                    return values if isinstance(values, dict) else {}
                finally:
                    await client.close()

            values = asyncio.run(read())
            product = str(values.get("ProductType") or "")
            data.update(
                {
                    "model": model_name(product),
                    "ios": str(values.get("ProductVersion") or ""),
                    "name": str(values.get("DeviceName") or ""),
                }
            )
        except Exception as exc:  # noqa: BLE001 - informational only
            LOG.debug("No se pudo leer la información del dispositivo: %s", exc)
        try:
            self.info.emit(data)
        except RuntimeError:
            # The window was destroyed before lockdown answered.
            pass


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
    """Legacy dialog kept for compatibility; the main window uses SettingsPage."""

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
        note.setObjectName("Faint")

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

    PAGE_INFO = {
        "home": ("Inicio", "Estado del iPhone, conexión y acceso rápido"),
        "controls": ("Controles", "Teclado, ratón y estado de entrada"),
        "video": ("Vídeo y audio", "Duplicación, calidad y latencia real"),
        "display": ("Pantalla", "Escalado y presentación de la ventana"),
        "connection": ("Conexión", "USB, Wi-Fi cifrado y seguridad del canal"),
        "performance": ("Rendimiento", "Métricas medidas en el PC"),
        "settings": ("Ajustes", "Configuración, diagnóstico y registros"),
    }

    NAV = (
        ("home", "Inicio", "home"),
        ("controls", "Controles", "keyboard"),
        ("video", "Vídeo y audio", "video"),
        ("display", "Pantalla", "display"),
        ("connection", "Conexión", "connection"),
        ("performance", "Rendimiento", "performance"),
        ("settings", "Ajustes", "settings"),
    )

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
        self._device_info: dict = {}
        self._queried_serial = ""
        self._info_worker = DeviceInfoWorker(self)
        self._closing = False
        self._width_combos: list = []
        self._fade_animation: QPropertyAnimation | None = None
        self._current_key = "home"
        self._fullscreen_key = "home"
        self._usb_connected = False
        self._wifi_active = False
        self._devices_present = False
        self._last_fps = 0.0

        self.setWindowTitle(f"iPhoneBridge {__version__}")
        self.setWindowIcon(QIcon(str(asset_path("iPhoneBridge.png"))))
        self.resize(1280, 860)
        self.setMinimumSize(1160, 700)

        self._build_ui()
        self._build_menu()

        self.usb_status.connect(self._on_usb_status)
        self.usb_ready.connect(self._on_usb_ready)
        self.wifi_found.connect(self._on_wifi_devices)
        self._info_worker.info.connect(self._on_device_info)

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

        # The USB tunnel and receiver are passive until the iPhone broadcasts.
        self._prepare_usb_receiver()
        self._sync_pages()
        self._refresh_session()

    # ---- UI -------------------------------------------------------------
    def _build_ui(self) -> None:
        self.view = VideoView()
        self.view.set_sensitivity(self.config.mouse_sensitivity)
        self.view.set_pointer_visible(self.config.show_pointer)

        self.home_page = HomePage(self)
        self.controls_page = ControlsPage(self)
        self.video_page = VideoPage(self, self.view)
        self.display_page = DisplayPage(self)
        self.connection_page = ConnectionPage(self)
        self.performance_page = PerformancePage(self)
        self.settings_page = SettingsPage(self)

        # Test-facing and programmatic aliases to real widgets.
        self.usb_combo = self.connection_page.usb_combo
        self.usb_refresh = self.connection_page.usb_refresh
        self.usb_connect = self.connection_page.usb_connect
        self.usb_disconnect = self.connection_page.usb_disconnect
        self.usb_state = self.connection_page.usb_state
        self.wifi_host = self.connection_page.wifi_host
        self.wifi_port = self.connection_page.wifi_port
        self.wifi_code = self.connection_page.wifi_code
        self.wifi_discovered = self.connection_page.wifi_discovered
        self.wifi_scan = self.connection_page.wifi_scan
        self.wifi_connect = self.connection_page.wifi_connect
        self.wifi_disconnect = self.connection_page.wifi_disconnect
        self.wifi_state = self.connection_page.wifi_state
        self.log_view = self.settings_page.log_view
        self.metric_labels = self.performance_page.metric_labels

        self._pages = {
            "home": self._wrap(self.home_page),
            "controls": self._wrap(self.controls_page),
            "video": self._wrap(self.video_page),
            "display": self._wrap(self.display_page),
            "connection": self._wrap(self.connection_page),
            "performance": self._wrap(self.performance_page),
            "settings": self._wrap(self.settings_page),
        }

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = self._build_sidebar()
        root.addWidget(self.sidebar, 0)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addWidget(self._build_topbar(), 0)

        self.stack = QStackedWidget()
        for key, _, _ in self.NAV:
            self.stack.addWidget(self._pages[key])
        content_layout.addWidget(self.stack, 1)
        root.addWidget(content, 1)
        self.setCentralWidget(central)

        self.video_page.attach_to_window()
        self.display_page.attach_to_window()

        self.view.control_changed.connect(self._on_control_changed)
        self.view.fullscreen_requested.connect(self.toggle_fullscreen)

        self.status = QLabel("Listo. Conecta el iPhone por USB y pulsa «Conectar por USB».")
        self.status.setObjectName("Muted")
        self.status.setWordWrap(True)
        self.statusBar().addWidget(self.status, 1)
        self.statusBar().setSizeGripEnabled(False)

        self.navigate_to("home", animate=False)

    def _wrap(self, page: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(page)
        return scroll

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(238)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 18, 14, 16)
        layout.setSpacing(8)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        mark = QLabel()
        mark.setPixmap(logo_pixmap(38))
        mark.setFixedSize(38, 38)
        brand.addWidget(mark)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        name = QLabel("iPhoneBridge")
        name.setObjectName("LogoTitle")
        sub = QLabel("Pantalla y control")
        sub.setObjectName("LogoSub")
        titles.addWidget(name)
        titles.addWidget(sub)
        brand.addLayout(titles, 1)
        layout.addLayout(brand)

        layout.addSpacing(14)
        section = QLabel("NAVEGACIÓN")
        section.setObjectName("SectionLabel")
        layout.addWidget(section)
        layout.addSpacing(2)

        self._nav_buttons: dict[str, NavButton] = {}
        for key, label, icon in self.NAV:
            button = NavButton(label, icon)
            button.clicked.connect(lambda _checked=False, k=key: self.navigate_to(k))
            layout.addWidget(button)
            self._nav_buttons[key] = button

        layout.addStretch(1)
        self.summary = SummaryCard()
        layout.addWidget(self.summary)
        version = QLabel(f"Versión {__version__}")
        version.setObjectName("Faint")
        version.setAlignment(Qt.AlignCenter)
        layout.addWidget(version)
        return sidebar

    def _build_topbar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("TopBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(26, 14, 26, 14)
        layout.setSpacing(12)

        titles = QVBoxLayout()
        titles.setSpacing(1)
        self.page_title = QLabel("Inicio")
        self.page_title.setObjectName("PageTitle")
        self.page_subtitle = QLabel("")
        self.page_subtitle.setObjectName("PageSubtitle")
        titles.addWidget(self.page_title)
        titles.addWidget(self.page_subtitle)
        layout.addLayout(titles, 1)

        self.pill = StatusPill("Sin conectar", "idle")
        layout.addWidget(self.pill, 0, Qt.AlignVCenter)
        return bar

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&Archivo")
        settings = QAction("Configuración…", self)
        settings.setShortcut("Ctrl+,")
        settings.triggered.connect(self.open_settings)
        logs = QAction("Abrir carpeta de registros", self)
        logs.triggered.connect(self.open_logs)
        snapshot = QAction("Guardar captura…", self)
        snapshot.triggered.connect(self.save_snapshot)
        quit_action = QAction("Salir", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(settings)
        file_menu.addAction(logs)
        file_menu.addAction(snapshot)
        file_menu.addSeparator()
        file_menu.addAction(quit_action)

        view_menu = self.menuBar().addMenu("&Ver")
        fullscreen = QAction("Pantalla completa", self)
        # Plain F11 goes to the iPhone while controlling; Ctrl+F11 is the
        # window-level shortcut so both actions stay reachable.
        fullscreen.setShortcut("Ctrl+F11")
        fullscreen.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(fullscreen)
        release = QAction("Liberar teclas y toque", self)
        release.setShortcut("Ctrl+Shift+R")
        release.triggered.connect(self.release_inputs)
        view_menu.addAction(release)

        help_menu = self.menuBar().addMenu("A&yuda")
        about = QAction("Acerca de iPhoneBridge", self)
        about.triggered.connect(self.show_about)
        help_menu.addAction(about)

    # ---- navigation -----------------------------------------------------
    def navigate_to(self, key: str, animate: bool = True) -> None:
        if key not in self._pages:
            return
        self._current_key = key
        page = self._pages[key]
        self.stack.setCurrentWidget(page)
        for page_key, button in self._nav_buttons.items():
            button.setChecked(page_key == key)
        title, subtitle = self.PAGE_INFO[key]
        self.page_title.setText(title)
        self.page_subtitle.setText(subtitle)
        if key == "home":
            image = self.view.current_image()
            if image is not None:
                self.home_page.set_preview(image)
        self._fade(page, animate)

    def _fade(self, page: QWidget, animate: bool) -> None:
        if self._fade_animation is not None:
            self._fade_animation.stop()
            self._fade_animation = None
        if not animate or not self.config.ui_animations:
            page.setGraphicsEffect(None)
            return
        effect = QGraphicsOpacityEffect(page)
        page.setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b"opacity", self)
        animation.setDuration(170)
        animation.setStartValue(0.2)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.OutCubic)
        animation.finished.connect(lambda: page.setGraphicsEffect(None))
        self._fade_animation = animation
        animation.start()

    # ---- device list ----------------------------------------------------
    def refresh_devices(self) -> None:
        self._refresh_devices()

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

        self._devices_present = bool(devices)
        if devices:
            self.usb_combo.setEnabled(True)
            self.usb_connect.setEnabled(not self._usb_connected)
            self.usb_state.setText(
                f"{len(devices)} iPhone detectado. Pulsa «Conectar por USB»."
            )
            self.usb_state.setStyleSheet("color:#6BE3B0;font-size:11px;")
            serial = self._selected_serial() or devices[0]["serial"]
            name = devices[0]["name"] if len(devices) == 1 else "iPhone"
            self.home_page.set_device(
                name,
                self._device_info.get("model", ""),
                self._device_info.get("ios", ""),
                serial,
            )
            self._request_device_info(serial)
        else:
            self.usb_combo.setEnabled(False)
            self.usb_connect.setEnabled(False)
            self._device_info = {}
            self._queried_serial = ""
            if error:
                self.usb_state.setText(
                    "No se pudo consultar usbmuxd: "
                    f"{error}. Instala Apple Devices o iTunes y conecta el cable."
                )
            else:
                self.usb_state.setText("Sin iPhone detectado por USB.")
            self.usb_state.setStyleSheet("color:#F08A96;font-size:11px;")
            self.home_page.set_device("", "", "", "")
        self.connection_page.usb_model.set_value(
            self._device_info.get("model", "—") or "—"
        )
        self.connection_page.usb_ios.set_value(
            self._device_info.get("ios", "—") or "—"
        )
        self._refresh_session()

    def _request_device_info(self, serial: str) -> None:
        if not serial or serial == self._queried_serial:
            return
        self._queried_serial = serial
        self._info_worker.request(serial)

    def _on_device_info(self, info: dict) -> None:
        serial = str(info.get("serial") or "")
        if not serial:
            return
        self._device_info = info
        model = str(info.get("model") or "")
        ios = str(info.get("ios") or "")
        name = str(info.get("name") or "") or model or "iPhone"
        if serial == (self._selected_serial() or serial):
            self.home_page.set_device(name, model, ios, serial)
            self.connection_page.usb_model.set_value(model or "—")
            self.connection_page.usb_ios.set_value(ios or "—")
        LOG.info(
            "Dispositivo: %s · iOS %s · %s",
            model or "modelo no disponible",
            ios or "—",
            serial[:12],
        )
        self._refresh_session()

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
        self._last_fps = 0.0
        receiver.status_changed.connect(self._on_status)
        receiver.stats_changed.connect(self._update_stats)
        receiver.config_received.connect(self._on_config)
        self.metric_labels["transport"].setText(mode)
        self.home_page.set_transport(mode, receiver.running, receiver.connected)
        self.video_page.sync(self.config, mode)
        self._update_stats(receiver.snapshot())
        self._refresh_session()

    def _pump_frame(self) -> None:
        if self.receiver is None:
            return
        frame_id, image = self.receiver.take_latest()
        if image is not None and frame_id != self._last_frame_id:
            self._last_frame_id = frame_id
            self.view.set_frame(image)
            if self._current_key == "home":
                self.home_page.set_preview(image)

    # ---- USB ------------------------------------------------------------
    def start_all(self) -> None:
        self.start_usb_control()
        self._prepare_usb_receiver()
        if self.receiver is not None:
            self.receiver.start()
        try:
            self.tunnel.start()
        except Exception as exc:  # noqa: BLE001 - shown to the user
            LOG.error("Túnel USB: %s", exc)
            self._usb_error(str(exc))
        self._status("Iniciando túnel USB, vídeo y control…")
        self._refresh_session()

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
        self.usb_state.setStyleSheet("color:#F2C879;font-size:11px;")
        self.usb_connect.setEnabled(False)
        self.usb.start()
        self._status("Control USB: conectando…")
        self._set_pill("Conectando…", "busy")
        self._refresh_session()

    def stop_usb_control(self) -> None:
        if self.usb is not None:
            self.usb.close()
            self.usb = None
        self.view.set_absolute(False)
        self.view.set_input(None)
        self._usb_connected = False
        self.usb_disconnect.setEnabled(False)
        self.usb_connect.setEnabled(self._selected_serial() is not None)
        self.usb_state.setText("Control USB desconectado.")
        self.usb_state.setStyleSheet("color:#A1969D;font-size:11px;")
        self._set_pill("Sin conectar", "idle")
        self._refresh_session()

    def _usb_error(self, message: str) -> None:
        LOG.error(message)
        self.usb_state.setText(message)
        self.usb_state.setStyleSheet("color:#F08A96;font-size:11px;")
        self._set_pill("Error USB", "error")
        self._refresh_session()

    # ---- Wi-Fi ----------------------------------------------------------
    def scan_wifi(self) -> None:
        self.wifi_scan.setEnabled(False)
        self.wifi_state.setText("Buscando iPhones en la red local…")
        self.wifi_state.setStyleSheet("color:#F2C879;font-size:11px;")
        threading.Thread(target=self._scan_wifi, name="wifi-scan", daemon=True).start()

    def _scan_wifi(self) -> None:
        from .discovery import discover

        try:
            devices = discover(timeout=2.0)
        except Exception as exc:  # noqa: BLE001
            devices = []
            LOG.warning("Descubrimiento Wi-Fi falló: %s", exc)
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
            self.wifi_state.setStyleSheet("color:#6BE3B0;font-size:11px;")
            self._pick_discovered(0)
        else:
            self.wifi_state.setText(
                "No se encontró ningún iPhone. Escribe la IP a mano o activa "
                "la transmisión Wi-Fi en la app del iPhone."
            )
            self.wifi_state.setStyleSheet("color:#F08A96;font-size:11px;")

    def pick_discovered(self, index: int) -> None:
        self._pick_discovered(index)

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
        self._save_config()

        receiver = VideoReceiver(
            host=host,
            port=port,
            max_width=self.config.max_display_width,
            connector=lambda: connect_secure(host, port, code),
        )
        self._adopt_receiver(receiver, "Wi-Fi cifrado")
        receiver.start()
        self._wifi_active = True
        self.wifi_connect.setEnabled(False)
        self.wifi_disconnect.setEnabled(True)
        self.wifi_state.setText("Wi-Fi: autenticando y conectando…")
        self.wifi_state.setStyleSheet("color:#F2C879;font-size:11px;")
        self.connection_page.set_security(
            "Canal Wi-Fi enlazando",
            "El código se verifica con HMAC-SHA256 y la sesión deriva claves con "
            "HKDF-SHA256. El vídeo se cifra con AES-256-GCM cuando el handshake "
            "termina. El control sigue siendo exclusivo del cable USB.",
            "busy",
        )
        self._set_pill("Wi-Fi conectando…", "busy")
        self._status("Wi-Fi: conectando y autenticando con el iPhone…")
        self._refresh_session()

    def stop_wifi(self) -> None:
        if self._receiver_mode.startswith("Wi-Fi"):
            self._prepare_usb_receiver()
        self._wifi_active = False
        self.wifi_connect.setEnabled(True)
        self.wifi_disconnect.setEnabled(False)
        self.wifi_state.setText("Wi-Fi desconectado.")
        self.wifi_state.setStyleSheet("color:#A1969D;font-size:11px;")
        self.connection_page.set_security(
            "Sin canal Wi-Fi activo",
            "El modo Wi-Fi exige el código de emparejamiento antes de enviar "
            "vídeo. El control permanece en el cable USB.",
            "idle",
        )
        self._set_pill("Sin conectar", "idle")
        self._refresh_session()

    # ---- session --------------------------------------------------------
    def stop_all(self) -> None:
        self.stop_wifi()
        if self.receiver is not None:
            self.receiver.stop()
        self.tunnel.stop()
        self.stop_usb_control()
        self._status("Todo detenido.")
        self._refresh_session()

    def reconnect_connection(self) -> None:
        if self._receiver_mode.startswith("Wi-Fi") or self._wifi_active:
            self.stop_wifi()
            self._status(
                "Wi-Fi detenido. Escribe el código y pulsa «Conectar por Wi-Fi» "
                "para volver a enlazar."
            )
        else:
            self.stop_all()
            self.start_all()
        self.navigate_to("connection")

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
        elif "en directo" in lowered:
            self._set_pill("Vídeo en directo", "ok")
        elif "conectado" in lowered or "listo" in lowered:
            self._set_pill("Conectado", "ok")
        elif "esperando" in lowered or "buscando" in lowered or "conectando" in lowered:
            self._set_pill("Conectando…", "busy")
        if self._receiver_mode.startswith("Wi-Fi") and "rechaz" in lowered:
            self.connection_page.set_security(
                "Wi-Fi rechazado",
                "El iPhone no aceptó el código o la sesión. Comprueba que el "
                "código mostrado en la app del iPhone coincide y vuelve a "
                "intentarlo. No se ha enviado vídeo sin autenticar.",
                "error",
            )
        if self._receiver_mode.startswith("Wi-Fi") and message.startswith(
            ("Conectado.", "Vídeo en directo")
        ):
            self.connection_page.set_security(
                "Canal Wi-Fi cifrado",
                "Handshake completado. El vídeo viaja cifrado con AES-256-GCM "
                "usando claves derivadas con HKDF-SHA256 y verificadas con "
                "HMAC-SHA256. El control sigue siendo exclusivo del cable USB.",
                "ok",
            )
        self._refresh_session()

    def _on_config(self, info: dict) -> None:
        self._codec = str(info.get("codec") or "H.264")
        self.metric_labels["codec"].setText(self._codec)
        width = info.get("width")
        height = info.get("height")
        if width and height:
            self.metric_labels["resolution"].setText(f"{width} × {height}")
        self.video_page.set_config(info)
        LOG.info(
            "Configuración del iPhone: %s×%s %s (protocolo v%s)",
            width,
            height,
            self._codec,
            info.get("proto", 1),
        )

    def _update_stats(self, stats: dict) -> None:
        self._last_fps = float(stats.get("fps", 0.0) or 0.0)
        self.performance_page.push_stats(stats)
        self.video_page.set_stats(stats)
        self.home_page.set_stats(self._last_fps, stats.get("latency_ms"))
        self._refresh_session()

    def _on_usb_status(self, message: str) -> None:
        self.usb_state.setText(message)
        self.usb_state.setStyleSheet("color:#F2C879;font-size:11px;")
        self.controls_page.channel_line.set_state(
            message, "ok" if "listo" in message.lower() else "busy"
        )
        LOG.info("USB: %s", message)

    def _on_usb_ready(self, ready: bool) -> None:
        self._usb_connected = bool(ready)
        if ready:
            self.usb_state.setText("Control USB conectado: ratón y teclado listos.")
            self.usb_state.setStyleSheet("color:#6BE3B0;font-size:11px;")
            self.usb_disconnect.setEnabled(True)
            self.usb_connect.setEnabled(False)
            self._set_pill("USB conectado", "ok")
        else:
            self.usb_state.setText("Control USB: sin conexión.")
            self.usb_state.setStyleSheet("color:#F08A96;font-size:11px;")
            self.usb_disconnect.setEnabled(False)
            self.usb_connect.setEnabled(self._selected_serial() is not None)
            self._set_pill("USB sin conexión", "error")
        self._refresh_session()

    def _on_control_changed(self, active: bool) -> None:
        self._refresh_session()
        if active:
            self._status("Control relativo activo (F8 para salir).")

    def _set_pill(self, text: str, kind: str) -> None:
        self.pill.set_state(text, kind)

    def _refresh_session(self) -> None:
        if not hasattr(self, "home_page"):
            return
        receiver = self.receiver
        wifi_online = bool(
            self._wifi_active and receiver is not None and receiver.connected
        )
        video_live = bool(receiver is not None and receiver.connected and self._last_fps > 0)

        usb = (
            ("Conectado", "ok")
            if self._usb_connected
            else (("Detectado · sin control", "busy") if self._devices_present else ("Sin detectar", "idle"))
        )
        control = (
            ("Activo", "ok")
            if self._usb_connected
            else ("Inactivo", "idle")
        )
        wifi = (
            ("Conectado", "ok")
            if wifi_online
            else (("Conectando…", "busy") if self._wifi_active else ("Inactivo", "idle"))
        )
        if video_live:
            video = (f"En directo · {self._last_fps:.0f} fps", "ok")
        elif receiver is not None and receiver.running:
            video = ("Esperando vídeo", "busy")
        else:
            video = ("Detenido", "idle")

        self.home_page.set_session(usb, control, wifi, video)
        self.home_page.set_transport(
            self._receiver_mode or "—",
            bool(receiver is not None and receiver.running),
            bool(receiver is not None and receiver.connected),
        )
        self.home_page.set_control(self._usb_connected)
        self.controls_page.set_state(
            self._usb_connected,
            self._usb_connected,
            self.view.absolute,
        )
        if video_live:
            self.video_page.set_state(
                f"{self._receiver_mode} · {self._last_fps:.1f} fps en directo"
            )
        elif receiver is not None and receiver.running:
            self.video_page.set_state(f"{self._receiver_mode} · esperando vídeo")
        else:
            self.video_page.set_state("Transmisión detenida")

        name = self._display_name()
        if self._usb_connected:
            detail = "Control USB y vídeo listos"
            kind = "ok"
        elif wifi_online:
            detail = "Vídeo Wi-Fi cifrado"
            kind = "ok"
        elif self._devices_present:
            detail = "Detectado, sin control"
            kind = "busy"
        else:
            detail = "Conecta el cable o usa Wi-Fi"
            kind = "idle"
        self.summary.set_state(name, detail, kind)

    def _display_name(self) -> str:
        info = self._device_info
        if info.get("model"):
            return str(info["model"])
        if info.get("name"):
            return str(info["name"])
        serial = self._selected_serial()
        if serial:
            return f"iPhone …{str(serial)[-4:]}"
        return "iPhone"

    # ---- settings / logs ------------------------------------------------
    def open_settings(self) -> None:
        self.navigate_to("settings")

    def apply_settings(
        self,
        port: int,
        width: int,
        sensitivity: float,
        require_usb: bool,
    ) -> None:
        old_width = self.config.max_display_width
        self.config.local_video_port = int(port)
        self.config.require_usb = bool(require_usb)
        self.config.mouse_sensitivity = float(sensitivity)
        self.view.set_sensitivity(self.config.mouse_sensitivity)
        if int(width) != old_width:
            self.apply_video_width(int(width))
        else:
            self._save_config()
        self._sync_pages()
        self._status(
            "Configuración guardada. El puerto se aplica al reconectar el túnel."
        )

    def apply_video_width(self, width: int) -> None:
        width = max(0, int(width))
        changed = width != self.config.max_display_width
        self.config.max_display_width = width
        self._save_config()
        self._sync_width_combos()
        self.display_page.sync(self.config)
        self.video_page.sync(self.config)
        if not changed or self.receiver is None:
            return
        if self._receiver_mode.startswith("Wi-Fi"):
            self._status(
                "El nuevo ancho se aplicará al volver a conectar el Wi-Fi."
            )
            return
        was_running = self.receiver.running
        self.receiver.stop()
        self._prepare_usb_receiver()
        if was_running:
            self.receiver.start()
        label = "nativa" if width == 0 else f"{width} px"
        self._status(f"Calidad de vídeo aplicada: {label}.")
        self._refresh_session()

    def register_width_combo(self, combo) -> None:
        if combo not in self._width_combos:
            self._width_combos.append(combo)
        self._sync_width_combos()

    def _sync_width_combos(self) -> None:
        for combo in self._width_combos:
            index = combo.findData(self.config.max_display_width)
            if index >= 0 and index != combo.currentIndex():
                combo.blockSignals(True)
                combo.setCurrentIndex(index)
                combo.blockSignals(False)

    def set_sensitivity(self, value: float, persist: bool = False) -> None:
        self.config.mouse_sensitivity = float(value)
        self.view.set_sensitivity(self.config.mouse_sensitivity)
        self.controls_page.slider.blockSignals(True)
        self.controls_page.slider.setValue(
            max(20, min(300, int(self.config.mouse_sensitivity * 100)))
        )
        self.controls_page.slider_label.setText(f"{self.config.mouse_sensitivity:.1f}×")
        self.controls_page.slider.blockSignals(False)
        self.settings_page.sensitivity.blockSignals(True)
        self.settings_page.sensitivity.setValue(self.config.mouse_sensitivity)
        self.settings_page.sensitivity.blockSignals(False)
        if persist:
            self._save_config()
            self._status(
                f"Sensibilidad guardada: {self.config.mouse_sensitivity:.1f}×."
            )

    def set_show_pointer(self, checked: bool, persist: bool = True) -> None:
        self.config.show_pointer = bool(checked)
        self.view.set_pointer_visible(self.config.show_pointer)
        for widget in (self.display_page.pointer, self.settings_page.show_pointer):
            widget.blockSignals(True)
            widget.setChecked(self.config.show_pointer)
            widget.blockSignals(False)
        if persist:
            self._save_config()

    def set_ui_preferences(self, animations: bool, show_pointer: bool) -> None:
        self.config.ui_animations = bool(animations)
        self.config.show_pointer = bool(show_pointer)
        self.view.set_pointer_visible(self.config.show_pointer)
        self.display_page.pointer.blockSignals(True)
        self.display_page.pointer.setChecked(self.config.show_pointer)
        self.display_page.pointer.blockSignals(False)
        self._save_config()
        self._status("Apariencia actualizada.")

    def _sync_pages(self) -> None:
        self.controls_page.sync(self.config)
        self.video_page.sync(self.config, self._receiver_mode)
        self.display_page.sync(self.config)
        self.connection_page.sync(self.config)
        self.settings_page.sync(self.config)
        self._sync_width_combos()

    def _save_config(self) -> None:
        try:
            self.config.save()
        except OSError as exc:
            QMessageBox.warning(self, "Configuración", f"No se pudo guardar: {exc}")

    # ---- display / media actions ---------------------------------------
    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.restore_window()
            return
        self._fullscreen_key = self._current_key
        self.navigate_to("video", animate=False)
        self.sidebar.setVisible(False)
        self.menuBar().setVisible(False)
        self.statusBar().setVisible(False)
        self.findChild(QFrame, "TopBar").setVisible(False)
        self.showFullScreen()
        self.view.setFocus()

    def restore_window(self) -> None:
        self.showNormal()
        self.sidebar.setVisible(True)
        self.menuBar().setVisible(True)
        self.statusBar().setVisible(True)
        top = self.findChild(QFrame, "TopBar")
        if top is not None:
            top.setVisible(True)
        self.navigate_to(self._fullscreen_key or "home")

    def fit_window_to_video(self) -> None:
        image = self.view.current_image()
        if image is None or image.isNull():
            QMessageBox.information(
                self, "Pantalla", "Todavía no hay vídeo para ajustar la ventana."
            )
            return
        screen = self.screen().availableGeometry()
        ratio = image.width() / max(1, image.height())
        max_width = max(640, int(screen.width() * 0.86) - 250)
        max_height = max(480, int(screen.height() * 0.86) - 130)
        width = min(max_width, int(max_height * ratio))
        height = int(width / ratio) + 130
        if height > max_height:
            height = max_height
            width = int((height - 130) * ratio) + 250
        self.resize(max(760, width + 250), max(560, height))
        self._status("Ventana ajustada a la relación de aspecto del vídeo.")

    def save_snapshot(self) -> None:
        image = self.view.current_image()
        if image is None or image.isNull():
            QMessageBox.information(
                self, "Captura", "Todavía no hay un fotograma que guardar."
            )
            return
        pictures = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)
        base = Path(pictures) if pictures else Path.home()
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        default = str(base / f"iPhoneBridge-{stamp}.png")
        path, _ = QFileDialog.getSaveFileName(
            self, "Guardar captura", default, "Imagen PNG (*.png)"
        )
        if not path:
            return
        if not path.lower().endswith(".png"):
            path += ".png"
        if image.save(path, "PNG"):
            self._status(f"Captura guardada en {path}")
        else:
            QMessageBox.warning(self, "Captura", "No se pudo guardar la imagen.")

    def release_inputs(self) -> None:
        if self.usb is None:
            self._status("No hay control USB activo; no se envió ninguna orden.")
            return
        self.view.release_inputs()
        self._status("Orden de liberación enviada al iPhone.")
        self._refresh_session()

    def reset_stats(self) -> None:
        if self.receiver is not None:
            self.receiver.reset_stats()
        self.performance_page.reset()
        self._last_fps = 0.0
        self.home_page.set_stats(0.0, None)
        self._status("Contadores de rendimiento reiniciados.")
        self._refresh_session()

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
            "<p style='color:#8B8188'>Registro: "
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
        apply_theme(app)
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
