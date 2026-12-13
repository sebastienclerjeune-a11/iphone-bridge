"""The seven iPhoneBridge sections.

Pages only build widgets and forward user intents to ``MainWindow``. The
networking, decoding and input code stays in the existing modules untouched.
"""

from __future__ import annotations

import os
import threading

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
    QApplication,
)

from ..config import Config, config_path
from ..logging_setup import log_directory, log_path
from ..resources import asset_path
from ..version import __version__
from .icons import make_icon, make_pixmap
from .theme import Palette
from .widgets import (
    Card,
    Divider,
    Field,
    InfoRow,
    MetricCard,
    Notice,
    PreviewSurface,
    Sparkline,
    StatusLine,
    make_button,
)

WIDTH_CHOICES = [
    ("Nativa del iPhone (más carga)", 0),
    ("1440 px", 1440),
    ("1080 px", 1080),
    ("900 px · equilibrado", 900),
    ("720 px · más fluido", 720),
]


def _add_width_choices(combo: QComboBox) -> None:
    for label, value in WIDTH_CHOICES:
        combo.addItem(label, value)


def _format_bitrate(kbps: float) -> str:
    if kbps >= 1000:
        return f"{kbps / 1000:.2f} Mbps"
    return f"{kbps:.0f} kbps"


def _format_uptime(seconds: float) -> str:
    total = int(seconds)
    minutes, secs = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours} h {minutes} min"
    return f"{minutes} min {secs} s"


def _format_latency(value) -> str:
    if value is None:
        return "— sin marca"
    return f"{float(value):.0f} ms"


def _chip(text: str) -> QLabel:
    label = QLabel(text)
    label.setAlignment(Qt.AlignCenter)
    label.setStyleSheet(
        "background:#191921;border:1px solid #2C2C37;border-radius:6px;"
        "padding:3px 7px;color:#E3A9B8;font-size:10px;font-weight:600;"
    )
    return label


def _mapping_row(key: str, description: str) -> QWidget:
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 2, 0, 2)
    layout.setSpacing(10)
    chip = _chip(key)
    chip.setMinimumWidth(96)
    layout.addWidget(chip, 0)
    text = QLabel(description)
    text.setObjectName("Muted")
    text.setWordWrap(True)
    layout.addWidget(text, 1)
    return row


class HomePage(QWidget):
    def __init__(self, window, parent=None) -> None:
        super().__init__(parent)
        self.window = window
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 16, 26, 24)
        root.setSpacing(16)

        stats = QHBoxLayout()
        stats.setSpacing(14)
        self.device_card = MetricCard("Dispositivo", "Sin iPhone", "Conecta por USB o Wi-Fi")
        self.connection_card = MetricCard("Conexión", "—", "Sin canal activo")
        self.video_card = MetricCard("Vídeo", "— fps", "Sin transmisión")
        self.control_card = MetricCard("Control", "Inactivo", "Ratón y teclado por USB")
        for card in (
            self.device_card,
            self.connection_card,
            self.video_card,
            self.control_card,
        ):
            stats.addWidget(card, 1)
        root.addLayout(stats)

        main = QHBoxLayout()
        main.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(16)
        preview_card = Card(
            "Vista en directo",
            "Espejo de la pantalla del iPhone. El vídeo no se reenvía a Internet.",
        )
        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        start = make_button("Iniciar todo (USB)", "primary", "play")
        start.clicked.connect(self.window.start_all)
        stop = make_button("Detener", "danger", "stop")
        stop.clicked.connect(self.window.stop_all)
        scan = make_button("Buscar Wi-Fi", "ghost", "wifi")
        scan.clicked.connect(self.window.scan_wifi)
        connection = make_button("Conexión", "ghost", "connection")
        connection.clicked.connect(lambda: self.window.navigate_to("connection"))
        action_row.addWidget(start)
        action_row.addWidget(stop)
        action_row.addStretch(1)
        action_row.addWidget(scan)
        action_row.addWidget(connection)
        preview_card.add_layout(action_row)
        self.preview = PreviewSurface()
        preview_card.add(self.preview, 1)
        left.addWidget(preview_card, 1)

        right = QVBoxLayout()
        right.setSpacing(16)
        session_card = Card("Estado de la sesión")
        self.usb_line = StatusLine("USB", "Sin detectar")
        self.control_line = StatusLine("Control", "Inactivo")
        self.wifi_line = StatusLine("Wi-Fi", "Inactivo")
        self.video_line = StatusLine("Vídeo", "Detenido")
        for line in (self.usb_line, self.control_line, self.wifi_line, self.video_line):
            session_card.add(line)
            session_card.add(Divider())
        right.addWidget(session_card)

        device_card = Card("Dispositivo")
        self.model_row = InfoRow("Modelo", "—")
        self.ios_row = InfoRow("iOS", "—")
        self.serial_row = InfoRow("Serie", "—")
        device_card.add(self.model_row)
        device_card.add(self.ios_row)
        device_card.add(self.serial_row)
        right.addWidget(device_card)
        right.addStretch(1)

        right_holder = QWidget()
        right_holder.setLayout(right)
        right_holder.setMinimumWidth(310)
        right_holder.setMaximumWidth(380)
        main.addLayout(left, 1)
        main.addWidget(right_holder)
        root.addLayout(main, 1)

        root.addWidget(
            Notice(
                "Wi-Fi es solo vídeo",
                "iOS no permite inyectar toques del sistema por red sin jailbreak. "
                "Para ratón y teclado usa el cable USB.",
                "wifi",
            )
        )

        self._video_kind = "idle"

    # ---- updates from MainWindow ---------------------------------------
    def set_device(self, name: str, model: str, ios: str, serial: str) -> None:
        self.device_card.set_value(name or "Sin iPhone", model or "Modelo no disponible")
        self.model_row.set_value(model or "—")
        self.ios_row.set_value(ios or "—")
        self.serial_row.set_value(serial or "—")

    def set_transport(
        self, transport: str, running: bool = False, connected: bool = False
    ) -> None:
        if transport == "—":
            self.connection_card.set_value("—", "Sin canal configurado")
        elif connected:
            self.connection_card.set_value(
                transport, "Canal activo · esperando vídeo", color=Palette.ok
            )
        elif running:
            self.connection_card.set_value(
                transport, "Receptor escuchando · esperando vídeo", color=Palette.warn
            )
        else:
            self.connection_card.set_value(
                transport, "Receptor preparado · sin iniciar"
            )

    def set_session(self, usb: tuple[str, str], control: tuple[str, str], wifi: tuple[str, str], video: tuple[str, str]) -> None:
        self.usb_line.set_state(*usb)
        self.control_line.set_state(*control)
        self.wifi_line.set_state(*wifi)
        self.video_line.set_state(*video)

    def set_control(self, active: bool) -> None:
        self.control_card.set_value(
            "Activo" if active else "Inactivo",
            "Ratón y teclado listos" if active else "Conecta el control por USB",
            color=Palette.ok if active else None,
        )

    def set_preview(self, image) -> None:
        self.preview.set_image(image)

    def set_stats(self, fps: float, latency) -> None:
        self.video_card.set_value(f"{fps:.0f} fps", _format_latency(latency) + " de latencia")
        if fps <= 0.05:
            self.video_line.set_state("Esperando vídeo", "busy")
        else:
            self.video_line.set_state("En directo", "ok")


class ControlsPage(QWidget):
    def __init__(self, window, parent=None) -> None:
        super().__init__(parent)
        self.window = window
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 16, 26, 24)
        root.setSpacing(16)

        top = QHBoxLayout()
        top.setSpacing(16)

        state_card = Card("Estado de entrada", "El control se envía por el canal CoreDevice del iPhone.")
        self.control_line = StatusLine("Control USB", "Desconectado")
        self.channel_line = StatusLine("Canal", "Sin abrir")
        self.mode_line = StatusLine("Modo del puntero", "Absoluto")
        for line in (self.control_line, self.channel_line, self.mode_line):
            state_card.add(line)
            state_card.add(Divider())
        actions = QHBoxLayout()
        actions.setSpacing(8)
        release = make_button("Liberar teclas y toque", "", "key")
        release.clicked.connect(self.window.release_inputs)
        open_connection = make_button("Ir a Conexión", "ghost", "connection")
        open_connection.clicked.connect(lambda: self.window.navigate_to("connection"))
        actions.addWidget(release)
        actions.addWidget(open_connection)
        actions.addStretch(1)
        state_card.add_layout(actions)
        top.addWidget(state_card, 2)

        sensitivity_card = Card(
            "Sensibilidad del puntero",
            "Se aplica al modo relativo (respaldo ESP32). El modo USB absoluto no tiene aceleración.",
        )
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(20, 300)
        self.slider.setValue(100)
        self.slider_label = QLabel("1.0×")
        self.slider_label.setObjectName("MetricValue")
        self.slider_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.slider.valueChanged.connect(self._on_slider)
        row = QHBoxLayout()
        row.addWidget(self.slider, 1)
        row.addWidget(self.slider_label)
        sensitivity_card.add_layout(row)
        save = make_button("Guardar sensibilidad", "primary", "check")
        save.clicked.connect(self._save_sensitivity)
        sensitivity_card.add(save)
        top.addWidget(sensitivity_card, 1)
        root.addLayout(top)

        mouse_card = Card("Ratón", "Clic y arrastre se traducen en toques reales del iPhone.")
        for key, text in (
            ("Mover", "Mueve el puntero visible sobre la pantalla del iPhone."),
            ("Clic izq.", "Toca en ese punto."),
            ("Arrastrar", "Desliza con el dedo mientras mantienes pulsado."),
            ("Clic der.", "Pulsación larga (menú contextual de iOS)."),
            ("Rueda", "Desplaza el contenido hacia arriba o abajo."),
        ):
            mouse_card.add(_mapping_row(key, text))
        keyboard_card = Card("Teclado", "Se escribe en el campo activo del iPhone.")
        for key, text in (
            ("Texto", "Letras, números y símbolos con transliteración ASCII."),
            ("Ctrl+C", "Combinaciones atómicas: Ctrl, Alt, Windows/Cmd y Shift."),
            ("F1–F12", "Teclas de función completas."),
            ("Flechas", "Inicio, Fin, RePág, AvPág, Supr e Insert."),
            ("Enter/Tab", "Enter, Tab, Esc, Backspace y Espacio."),
        ):
            keyboard_card.add(_mapping_row(key, text))
        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        bottom.addWidget(mouse_card, 1)
        bottom.addWidget(keyboard_card, 1)
        root.addLayout(bottom, 1)

        root.addWidget(
            Notice(
                "Anti-teclas-atascadas",
                "Al perder el foco, ocultar o cerrar la ventana se liberan el dedo y las "
                "teclas mantenidas. También puedes hacerlo a mano con el botón superior.",
                "key",
            )
        )

    def sync(self, config: Config) -> None:
        self.slider.blockSignals(True)
        self.slider.setValue(max(20, min(300, int(config.mouse_sensitivity * 100))))
        self.slider_label.setText(f"{config.mouse_sensitivity:.1f}×")
        self.slider.blockSignals(False)

    def _on_slider(self, value: int) -> None:
        self.slider_label.setText(f"{value / 100:.1f}×")
        self.window.set_sensitivity(value / 100, persist=False)

    def _save_sensitivity(self) -> None:
        self.window.set_sensitivity(self.slider.value() / 100, persist=True)

    def set_state(self, connected: bool, ready: bool, absolute: bool) -> None:
        self.control_line.set_state("Conectado" if connected else "Desconectado", "ok" if connected else "idle")
        self.channel_line.set_state("IndigoHID listo" if ready else ("Abriendo…" if connected else "Sin abrir"), "ok" if ready else ("busy" if connected else "idle"))
        if absolute:
            self.mode_line.set_state("Absoluto (USB)", "ok")
        elif connected:
            self.mode_line.set_state("Relativo (ESP32)", "busy")
        else:
            self.mode_line.set_state("Sin control activo", "idle")


class VideoPage(QWidget):
    def __init__(self, window, view, parent=None) -> None:
        super().__init__(parent)
        self.window = window
        self.view = view
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 16, 26, 24)
        root.setSpacing(16)

        video_card = Card(
            "Duplicación de pantalla",
            "El último fotograma se dibuja directamente; no se acumulan fotogramas atrasados.",
        )
        toolbar = QWidget()
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(6)
        self.state_label = QLabel("Esperando transmisión")
        self.state_label.setObjectName("Muted")
        toolbar_layout.addWidget(self.state_label)
        toolbar_layout.addStretch(1)
        fullscreen = make_button("Pantalla completa", "ghost", "fullscreen")
        fullscreen.clicked.connect(self.window.toggle_fullscreen)
        snapshot = make_button("Guardar captura", "ghost", "snapshot")
        snapshot.clicked.connect(self.window.save_snapshot)
        toolbar_layout.addWidget(fullscreen)
        toolbar_layout.addWidget(snapshot)
        video_card.add(toolbar)
        self.view.setMinimumHeight(430)
        video_card.add(self.view, 1)
        root.addWidget(video_card, 1)

        stats = QHBoxLayout()
        stats.setSpacing(14)
        self.resolution = MetricCard("Resolución", "—", "Enviada por el iPhone")
        self.fps = MetricCard("FPS", "0.0 fps", "Fotogramas por segundo")
        self.bitrate = MetricCard("Bitrate", "—", "Datos recibidos")
        self.latency = MetricCard("Latencia", "— sin marca", "Extremo a extremo")
        for card in (self.resolution, self.fps, self.bitrate, self.latency):
            stats.addWidget(card, 1)
        root.addLayout(stats)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        audio = Card("Audio", "Estado real de esta versión")
        badge = QLabel("NO DISPONIBLE")
        badge.setObjectName("Badge")
        audio.add(badge)
        audio_text = QLabel(
            "Esta versión transmite solo vídeo. ReplayKit puede entregar audio, pero "
            "sincronizarlo con baja latencia es un trabajo aparte y no se anuncia como "
            "disponible."
        )
        audio_text.setObjectName("Muted")
        audio_text.setWordWrap(True)
        audio.add(audio_text)
        audio.addStretch(1)
        bottom.addWidget(audio, 1)

        quality = Card("Calidad de renderizado", "Se aplica al decodificador del PC, no al iPhone.")
        self.quality = QComboBox()
        _add_width_choices(self.quality)
        self.quality.currentIndexChanged.connect(self._quality_changed)
        quality.add(Field("Ancho de vídeo", self.quality))
        apply_row = QHBoxLayout()
        apply = make_button("Aplicar calidad", "primary", "check")
        apply.clicked.connect(self._apply_quality)
        apply_row.addWidget(apply)
        apply_row.addStretch(1)
        quality.add_layout(apply_row)
        quality_note = QLabel(
            "Menos ancho reduce CPU y memoria; el iPhone sigue capturando a su "
            "resolución nativa."
        )
        quality_note.setObjectName("Muted")
        quality_note.setWordWrap(True)
        quality.add(quality_note)
        bottom.addWidget(quality, 1)
        root.addLayout(bottom)
        self._registered = False

    def attach_to_window(self) -> None:
        if not self._registered:
            self.window.register_width_combo(self.quality)
            self._registered = True

    def sync(self, config: Config, transport: str = "") -> None:
        self.attach_to_window()
        index = self.quality.findData(config.max_display_width)
        if index >= 0 and index != self.quality.currentIndex():
            self.quality.blockSignals(True)
            self.quality.setCurrentIndex(index)
            self.quality.blockSignals(False)
        if transport:
            self.state_label.setText(f"Transporte: {transport}")

    def _quality_changed(self, index: int) -> None:
        # No restart while scrolling the list: only on Apply.
        pass

    def _apply_quality(self) -> None:
        self.window.apply_video_width(int(self.quality.currentData()))

    def set_state(self, text: str) -> None:
        self.state_label.setText(text)

    def set_config(self, info: dict) -> None:
        width = info.get("width") or 0
        height = info.get("height") or 0
        if width and height:
            self.resolution.set_value(f"{width} × {height}", f"{info.get('codec', 'H.264')} · protocolo v{info.get('proto', 1)}")

    def set_stats(self, stats: dict) -> None:
        self.fps.set_value(f"{stats.get('fps', 0):.1f} fps")
        self.bitrate.set_value(_format_bitrate(float(stats.get("bitrate_kbps", 0.0))))
        self.latency.set_value(_format_latency(stats.get("latency_ms")))
        width = stats.get("width") or 0
        height = stats.get("height") or 0
        if width and height:
            self.resolution.set_value(f"{width} × {height}")


class DisplayPage(QWidget):
    def __init__(self, window, parent=None) -> None:
        super().__init__(parent)
        self.window = window
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 16, 26, 24)
        root.setSpacing(16)

        top = QHBoxLayout()
        top.setSpacing(16)
        presentation = Card("Presentación", "Controla la ventana sin tocar la captura del iPhone.")
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        fullscreen = make_button("Pantalla completa", "primary", "fullscreen")
        fullscreen.clicked.connect(self.window.toggle_fullscreen)
        restore = make_button("Restaurar ventana", "", "window")
        restore.clicked.connect(self.window.restore_window)
        fit = make_button("Ajustar al vídeo", "", "display")
        fit.clicked.connect(self.window.fit_window_to_video)
        buttons.addWidget(fullscreen)
        buttons.addWidget(restore)
        buttons.addWidget(fit)
        buttons.addStretch(1)
        presentation.add_layout(buttons)
        self.pointer = QCheckBox("Dibujar el puntero sobre el vídeo")
        self.pointer.toggled.connect(self._pointer_changed)
        presentation.addWidget(self.pointer)
        hint = QLabel("F11 también alterna pantalla completa. Esc se envía al iPhone cuando el control está activo.")
        hint.setObjectName("Faint")
        hint.setWordWrap(True)
        presentation.addWidget(hint)
        presentation.addStretch(1)
        top.addWidget(presentation, 1)

        scaling = Card("Escalado", "El escalado ocurre en el PC, después de decodificar.")
        self.quality = QComboBox()
        _add_width_choices(self.quality)
        self.quality.currentIndexChanged.connect(self._quality_changed)
        scaling.add(Field("Ancho de renderizado", self.quality))
        apply = make_button("Aplicar escalado", "primary", "check")
        apply.clicked.connect(self._apply_quality)
        scaling.add(apply)
        scaling_note = QLabel(
            "Cambiar el ancho reinicia el decodificador; el vídeo se reanuda en "
            "cuanto llega el siguiente fotograma."
        )
        scaling_note.setObjectName("Muted")
        scaling_note.setWordWrap(True)
        scaling.add(scaling_note)
        scaling.addStretch(1)
        top.addWidget(scaling, 1)
        root.addLayout(top)

        behavior = Card("Comportamiento real", "Lo que la app hace y lo que iOS no permite.")
        for text in (
            "La relación de aspecto del iPhone se conserva siempre; no se deforma la imagen.",
            "La app no rota el vídeo: la orientación la decide iOS y ReplayKit.",
            "El contenido protegido por DRM se ve negro por diseño de iOS.",
            "La latencia se muestra solo cuando el flujo incluye marcas de tiempo reales.",
            "El control por Wi-Fi no existe sin jailbreak; el vídeo sí funciona.",
        ):
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 2, 0, 2)
            row_layout.setSpacing(9)
            icon = QLabel()
            icon.setPixmap(make_pixmap("check", Palette.ok, 16))
            icon.setFixedWidth(18)
            label = QLabel(text)
            label.setObjectName("Muted")
            label.setWordWrap(True)
            row_layout.addWidget(icon, 0, Qt.AlignTop)
            row_layout.addWidget(label, 1)
            behavior.add(row)
        root.addWidget(behavior)
        root.addStretch(1)
        self._registered = False

    def attach_to_window(self) -> None:
        if not self._registered:
            self.window.register_width_combo(self.quality)
            self._registered = True

    def sync(self, config: Config) -> None:
        self.attach_to_window()
        index = self.quality.findData(config.max_display_width)
        if index >= 0 and index != self.quality.currentIndex():
            self.quality.blockSignals(True)
            self.quality.setCurrentIndex(index)
            self.quality.blockSignals(False)
        self.pointer.blockSignals(True)
        self.pointer.setChecked(config.show_pointer)
        self.pointer.blockSignals(False)

    def _quality_changed(self, index: int) -> None:
        pass

    def _apply_quality(self) -> None:
        self.window.apply_video_width(int(self.quality.currentData()))

    def _pointer_changed(self, checked: bool) -> None:
        self.window.set_show_pointer(checked, persist=True)


class ConnectionPage(QWidget):
    def __init__(self, window, parent=None) -> None:
        super().__init__(parent)
        self.window = window
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 16, 26, 24)
        root.setSpacing(16)

        top = QHBoxLayout()
        top.setSpacing(16)

        usb_card = Card("USB", "Vídeo y control por el cable. Recomendado.")
        self.usb_combo = QComboBox()
        self.usb_combo.addItem("Buscando iPhone…", None)
        self.usb_combo.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        usb_card.add(Field("iPhone detectado", self.usb_combo))
        self.usb_refresh = make_button("Actualizar", "ghost", "refresh")
        self.usb_connect = make_button("Conectar por USB", "primary", "connection")
        self.usb_connect.setEnabled(False)
        self.usb_disconnect = make_button("Desconectar control", "danger", "stop")
        self.usb_disconnect.setEnabled(False)
        usb_buttons = QHBoxLayout()
        usb_buttons.setSpacing(8)
        usb_buttons.addWidget(self.usb_refresh)
        usb_buttons.addWidget(self.usb_connect, 1)
        usb_buttons.addWidget(self.usb_disconnect)
        usb_card.add_layout(usb_buttons)
        self.usb_state = QLabel("Sin iPhone detectado.")
        self.usb_state.setObjectName("Faint")
        self.usb_state.setWordWrap(True)
        usb_card.add(self.usb_state)
        self.usb_model = InfoRow("Modelo", "—")
        self.usb_ios = InfoRow("iOS", "—")
        usb_card.add(self.usb_model)
        usb_card.add(self.usb_ios)
        usb_card.addStretch(1)
        top.addWidget(usb_card, 1)

        wifi_card = Card(
            "Wi-Fi", "Solo vídeo. El canal se autentica y cifra al conectar."
        )
        host_row = QHBoxLayout()
        host_row.setSpacing(10)
        self.wifi_host = QLineEdit()
        self.wifi_host.setPlaceholderText("IP del iPhone, p. ej. 192.168.1.50")
        host_row.addWidget(Field("Dirección IP", self.wifi_host), 1)
        self.wifi_port = QSpinBox()
        self.wifi_port.setRange(1, 65535)
        self.wifi_port.setValue(5002)
        port_field = Field("Puerto", self.wifi_port)
        port_field.setFixedWidth(106)
        host_row.addWidget(port_field)
        wifi_card.add_layout(host_row)

        self.wifi_code = QLineEdit()
        self.wifi_code.setPlaceholderText("Código IB-… que muestra el iPhone")
        self.wifi_code.setEchoMode(QLineEdit.Password)
        code_row = QHBoxLayout()
        code_row.setSpacing(8)
        code_row.addWidget(Field("Código de emparejamiento", self.wifi_code), 1)
        self.wifi_reveal = QPushButton("Ver")
        self.wifi_reveal.setCheckable(True)
        self.wifi_reveal.setProperty("kind", "ghost")
        self.wifi_reveal.setCursor(Qt.PointingHandCursor)
        self.wifi_reveal.setFixedWidth(52)
        self.wifi_reveal.toggled.connect(self._toggle_code)
        code_row.addWidget(self.wifi_reveal, 0, Qt.AlignBottom)
        wifi_card.add_layout(code_row)

        self.wifi_discovered = QComboBox()
        self.wifi_discovered.setVisible(False)
        wifi_card.add(self.wifi_discovered)
        scan_row = QHBoxLayout()
        scan_row.setSpacing(8)
        self.wifi_scan = make_button("Buscar en la red", "", "search")
        self.wifi_connect = make_button("Conectar por Wi-Fi", "primary", "wifi")
        self.wifi_disconnect = make_button("Desconectar Wi-Fi", "danger", "stop")
        self.wifi_disconnect.setEnabled(False)
        scan_row.addWidget(self.wifi_scan)
        scan_row.addWidget(self.wifi_connect, 1)
        wifi_card.add_layout(scan_row)
        wifi_card.add(self.wifi_disconnect)
        self.wifi_state = QLabel("Introduce la IP y el código del iPhone.")
        self.wifi_state.setObjectName("Faint")
        self.wifi_state.setWordWrap(True)
        wifi_card.add(self.wifi_state)
        wifi_card.addStretch(1)
        top.addWidget(wifi_card, 1)
        root.addLayout(top)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        session = Card("Sesión")
        start = make_button("Iniciar todo (USB)", "primary", "play")
        start.clicked.connect(self.window.start_all)
        stop = make_button("Detener todo", "danger", "stop")
        stop.clicked.connect(self.window.stop_all)
        reconnect = make_button("Reconectar", "", "refresh")
        reconnect.clicked.connect(self.window.reconnect_connection)
        logs = make_button("Abrir registros", "ghost", "folder")
        logs.clicked.connect(self.window.open_logs)
        settings = make_button("Configuración", "ghost", "settings")
        settings.clicked.connect(lambda: self.window.navigate_to("settings"))
        session.add(start)
        session.add(stop)
        session.add(reconnect)
        session.add(logs)
        session.add(settings)
        session.addStretch(1)
        bottom.addWidget(session, 1)

        security = Card("Seguridad del canal", "Solo se muestra un mecanismo cuando está realmente en uso.")
        self.security_mode = QLabel("Sin canal activo")
        self.security_mode.setObjectName("Value")
        self.security_detail = QLabel(
            "El puerto USB no se expone a la red. El modo Wi-Fi exige el código de "
            "emparejamiento antes de enviar vídeo."
        )
        self.security_detail.setObjectName("Muted")
        self.security_detail.setWordWrap(True)
        security.add(self.security_mode)
        security.add(self.security_detail)
        security.add(Divider())
        security.add(InfoRow("Autenticación Wi-Fi", "HMAC-SHA256"))
        security.add(InfoRow("Derivación de claves", "HKDF-SHA256"))
        security.add(InfoRow("Cifrado Wi-Fi", "AES-256-GCM"))
        security.addStretch(1)
        bottom.addWidget(security, 1)
        root.addLayout(bottom)
        root.addStretch(1)

        self.usb_refresh.clicked.connect(self.window.refresh_devices)
        self.usb_connect.clicked.connect(self.window.start_usb_control)
        self.usb_disconnect.clicked.connect(self.window.stop_usb_control)
        self.wifi_scan.clicked.connect(self.window.scan_wifi)
        self.wifi_connect.clicked.connect(self.window.start_wifi)
        self.wifi_disconnect.clicked.connect(self.window.stop_wifi)
        self.wifi_discovered.currentIndexChanged.connect(self._pick_discovered)

    def _toggle_code(self, checked: bool) -> None:
        self.wifi_code.setEchoMode(QLineEdit.Normal if checked else QLineEdit.Password)
        self.wifi_reveal.setText("Ocultar" if checked else "Ver")
        self.wifi_reveal.setFixedWidth(64 if checked else 52)

    def _pick_discovered(self, index: int) -> None:
        self.window.pick_discovered(index)

    def sync(self, config: Config) -> None:
        self.wifi_port.setValue(config.wifi_port)
        if config.wifi_host and not self.wifi_host.text():
            self.wifi_host.setText(config.wifi_host)

    def set_security(self, mode: str, detail: str, kind: str = "idle") -> None:
        self.security_mode.setText(mode)
        self.security_detail.setText(detail)
        self.security_mode.setStyleSheet(
            f"font-weight:600;color:{Palette.ok if kind == 'ok' else Palette.danger if kind == 'error' else Palette.text};"
        )


class PerformancePage(QWidget):
    def __init__(self, window, parent=None) -> None:
        super().__init__(parent)
        self.window = window
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 16, 26, 24)
        root.setSpacing(16)

        self.metric_labels: dict[str, QLabel] = {}
        top = QHBoxLayout()
        top.setSpacing(14)
        fps_card = MetricCard("FPS reales", "0.0 fps", "Medidos en el PC")
        latency_card = MetricCard("Latencia", "— sin marca", "Extremo a extremo")
        bitrate_card = MetricCard("Bitrate", "—", "Tasa recibida")
        decode_card = MetricCard("Decodificación", "0.00 ms", "Tiempo de PyAV")
        for key, card in (
            ("fps", fps_card),
            ("latency", latency_card),
            ("bitrate", bitrate_card),
            ("decode", decode_card),
        ):
            self.metric_labels[key] = card.value
            top.addWidget(card, 1)
        root.addLayout(top)

        charts = QHBoxLayout()
        charts.setSpacing(16)
        fps_chart = Card("Historial de FPS", "Últimos valores medidos")
        self.fps_spark = Sparkline(Palette.crimson)
        fps_chart.add(self.fps_spark)
        charts.addWidget(fps_chart, 1)
        latency_chart = Card("Historial de latencia", "Solo fotogramas con marca de tiempo")
        self.latency_spark = Sparkline(Palette.info)
        latency_chart.add(self.latency_spark)
        charts.addWidget(latency_chart, 1)
        root.addLayout(charts)

        reset = make_button("Reiniciar contadores", "ghost", "refresh")
        reset.clicked.connect(self.window.reset_stats)
        details = Card(
            "Detalle de la transmisión",
            "Cifras contadas a partir de bytes y fotogramas reales.",
            action=reset,
        )
        grid = QGridLayout()
        grid.setHorizontalSpacing(26)
        grid.setVerticalSpacing(2)
        rows = (
            ("transport", "Transporte"),
            ("resolution", "Resolución"),
            ("codec", "Códec"),
            ("frames", "Fotogramas"),
            ("dropped", "Descartados"),
            ("uptime", "Tiempo conectado"),
        )
        for index, (key, caption) in enumerate(rows):
            row = InfoRow(caption)
            self.metric_labels[key] = row.value
            grid.addWidget(row, index // 2, index % 2)
        details.add_layout(grid)
        root.addWidget(details)
        root.addWidget(
            Notice(
                "Medición honesta",
                "La latencia solo aparece cuando el iPhone envía marcas de tiempo "
                "(protocolo v2). Si el flujo es v1 se muestra «sin marca» en lugar de "
                "inventar una cifra.",
                "performance",
            )
        )
        root.addStretch(1)

    def push_stats(self, stats: dict) -> None:
        fps = float(stats.get("fps", 0.0))
        self.metric_labels["fps"].setText(f"{fps:.1f} fps")
        self.metric_labels["bitrate"].setText(
            _format_bitrate(float(stats.get("bitrate_kbps", 0.0)))
        )
        self.metric_labels["decode"].setText(f"{stats.get('decode_ms', 0):.2f} ms")
        latency = stats.get("latency_ms")
        self.metric_labels["latency"].setText(_format_latency(latency))
        self.metric_labels["frames"].setText(str(stats.get("frames", 0)))
        self.metric_labels["dropped"].setText(str(stats.get("dropped", 0)))
        self.metric_labels["uptime"].setText(
            _format_uptime(float(stats.get("uptime_s", 0.0)))
        )
        width = stats.get("width") or 0
        height = stats.get("height") or 0
        if width and height:
            self.metric_labels["resolution"].setText(f"{width} × {height}")
        self.fps_spark.push(fps)
        if latency is not None:
            self.latency_spark.push(float(latency))

    def reset(self) -> None:
        self.fps_spark.clear()
        self.latency_spark.clear()
        for key in ("fps", "bitrate", "decode", "latency", "frames", "dropped", "uptime"):
            if key in ("fps",):
                self.metric_labels[key].setText("0.0 fps")
            elif key == "latency":
                self.metric_labels[key].setText("— sin marca")
            elif key == "bitrate":
                self.metric_labels[key].setText("—")
            elif key == "decode":
                self.metric_labels[key].setText("0.00 ms")
            else:
                self.metric_labels[key].setText("0")


class DiagnosticsWorker(QObject):
    done = Signal(str)

    def run(self) -> None:
        threading.Thread(target=self._run, daemon=True, name="diagnostics").start()

    def _run(self) -> None:
        lines = [f"iPhoneBridge {__version__}", ""]

        def check(label: str, action) -> None:
            try:
                action()
            except Exception as exc:  # noqa: BLE001 - shown to the user
                lines.append(f"FALLO   {label}: {exc}")
            else:
                lines.append(f"OK      {label}")

        def writable(path) -> None:
            directory = os.path.dirname(str(path)) or "."
            os.makedirs(directory, exist_ok=True)
            probe = os.path.join(directory, ".iphonebridge_write_test")
            with open(probe, "w", encoding="utf-8") as handle:
                handle.write("ok")
            os.remove(probe)

        check("usbmuxd / Apple Devices", lambda: __import__("pymobiledevice3.usbmux", fromlist=["x"]))
        check("control USB (IndigoHID)", lambda: __import__("pc.usb_hid", fromlist=["x"]))
        check(
            "criptografía (AES-GCM)",
            lambda: __import__("cryptography.hazmat.primitives.ciphers.aead", fromlist=["x"]),
        )
        check("canal Wi-Fi seguro", lambda: __import__("pc.security", fromlist=["x"]))
        check("receptor de vídeo", lambda: __import__("pc.video_receiver", fromlist=["x"]))
        check("icono incluido", lambda: asset_path("iPhoneBridge.png").exists() or (_ for _ in ()).throw(RuntimeError("falta el icono")))
        check("carpeta de configuración escribible", lambda: writable(config_path()))
        check("carpeta de registros escribible", lambda: writable(log_directory() / "probe.log"))
        lines.append("")
        lines.append("Diagnóstico completado.")
        try:
            self.done.emit("\n".join(lines))
        except RuntimeError:
            # The settings page was destroyed while checks were running.
            pass


class SettingsPage(QWidget):
    def __init__(self, window, parent=None) -> None:
        super().__init__(parent)
        self.window = window
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 16, 26, 24)
        root.setSpacing(16)

        top = QGridLayout()
        top.setHorizontalSpacing(16)
        top.setVerticalSpacing(16)

        general = Card("General", "Puerto, renderizado y comportamiento del control.")
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.width_spin = QSpinBox()
        self.width_spin.setRange(0, 4000)
        self.width_spin.setSingleStep(60)
        self.width_spin.setSpecialValueText("Nativa")
        self.sensitivity = QDoubleSpinBox()
        self.sensitivity.setRange(0.2, 3.0)
        self.sensitivity.setSingleStep(0.1)
        self.sensitivity.setDecimals(1)
        self.require_usb = QCheckBox("Usar solo iPhones conectados por USB")
        general.add(Field("Puerto local del túnel", self.port))
        general.add(Field("Ancho de vídeo (0 = nativo)", self.width_spin))
        general.add(Field("Sensibilidad del puntero", self.sensitivity))
        general.add(self.require_usb)
        save_general = make_button("Guardar cambios", "primary", "check")
        save_general.clicked.connect(self._save_general)
        general.add(save_general)
        general.addStretch(1)
        top.addWidget(general, 0, 0)

        appearance = Card("Apariencia", "Solo opciones que la app aplica de verdad.")
        self.animations = QCheckBox("Transiciones suaves entre secciones")
        self.show_pointer = QCheckBox("Dibujar el puntero sobre el vídeo")
        appearance.add(self.animations)
        appearance.add(self.show_pointer)
        save_appearance = make_button("Aplicar apariencia", "", "check")
        save_appearance.clicked.connect(self._save_appearance)
        appearance.add(save_appearance)
        appearance.add(Divider())
        appearance_note = QLabel(
            "El tema negro/vino es la identidad de iPhoneBridge. Los cambios de "
            "apariencia se guardan en tu configuración de usuario."
        )
        appearance_note.setObjectName("Muted")
        appearance_note.setWordWrap(True)
        appearance.add(appearance_note)
        appearance.addStretch(1)
        top.addWidget(appearance, 0, 1)

        diagnostics = Card("Diagnóstico", "Comprobaciones locales, sin enviar datos.")
        self.diag_run = make_button("Ejecutar diagnóstico", "", "performance")
        self.diag_run.clicked.connect(self._run_diagnostics)
        self.diag_output = QPlainTextEdit()
        self.diag_output.setReadOnly(True)
        self.diag_output.setFixedHeight(158)
        self.diag_output.setPlainText("Pulsa «Ejecutar diagnóstico» para comprobar los componentes.")
        diagnostics.add(self.diag_run)
        diagnostics.add(self.diag_output)
        top.addWidget(diagnostics, 1, 0)

        about = Card("Acerca de iPhoneBridge", f"Versión {__version__}")
        about_text = QLabel(
            "Pantalla y control de un iPhone desde Windows, sin jailbreak. "
            "Vídeo ReplayKit + VideoToolbox, decodificación PyAV y control "
            "CoreDevice/IndigoHID."
        )
        about_text.setObjectName("Muted")
        about_text.setWordWrap(True)
        about.add(about_text)
        links = QHBoxLayout()
        links.setSpacing(8)
        repo = make_button("Repositorio", "ghost", "link")
        repo.clicked.connect(
            lambda: QDesktopServices.openUrl(
                QUrl("https://github.com/sebastienclerjeune-a11/iphone-bridge")
            )
        )
        info = make_button("Información", "ghost", "info")
        info.clicked.connect(self.window.show_about)
        logs = make_button("Registros", "ghost", "folder")
        logs.clicked.connect(self.window.open_logs)
        links.addWidget(repo)
        links.addWidget(info)
        links.addWidget(logs)
        links.addStretch(1)
        about.add_layout(links)
        about.body.addStretch(1)
        top.addWidget(about, 1, 1)
        top.setColumnStretch(0, 1)
        top.setColumnStretch(1, 1)
        root.addLayout(top)

        logs_card = Card("Registro", "Mensajes en vivo de la aplicación.")
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(2000)
        self.log_view.setStyleSheet("font-family:Consolas,monospace;font-size:11px;")
        self.log_view.setMinimumHeight(160)
        logs_card.add(self.log_view, 1)
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        copy = make_button("Copiar", "ghost", "copy")
        copy.clicked.connect(
            lambda: QApplication.clipboard().setText(self.log_view.toPlainText())
        )
        clear = make_button("Limpiar", "ghost", "trash")
        clear.clicked.connect(self.log_view.clear)
        folder = make_button("Abrir carpeta", "ghost", "folder")
        folder.clicked.connect(self.window.open_logs)
        path_label = QLabel(str(log_path()))
        path_label.setObjectName("Faint")
        path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        buttons.addWidget(copy)
        buttons.addWidget(clear)
        buttons.addWidget(folder)
        buttons.addStretch(1)
        buttons.addWidget(path_label)
        logs_card.add_layout(buttons)
        root.addWidget(logs_card, 1)

        self._worker = DiagnosticsWorker(self)
        self._worker.done.connect(self._diagnostics_done)

    # ---- settings -------------------------------------------------------
    def sync(self, config: Config) -> None:
        self.port.setValue(config.local_video_port)
        self.width_spin.setValue(config.max_display_width)
        self.sensitivity.setValue(config.mouse_sensitivity)
        self.require_usb.setChecked(config.require_usb)
        self.animations.setChecked(config.ui_animations)
        self.show_pointer.setChecked(config.show_pointer)

    def _save_general(self) -> None:
        self.window.apply_settings(
            port=self.port.value(),
            width=self.width_spin.value(),
            sensitivity=self.sensitivity.value(),
            require_usb=self.require_usb.isChecked(),
        )

    def _save_appearance(self) -> None:
        self.window.set_ui_preferences(
            animations=self.animations.isChecked(),
            show_pointer=self.show_pointer.isChecked(),
        )

    def _run_diagnostics(self) -> None:
        self.diag_run.setEnabled(False)
        self.diag_output.setPlainText("Ejecutando comprobaciones…")
        self._worker.run()

    def _diagnostics_done(self, text: str) -> None:
        self.diag_output.setPlainText(text)
        self.diag_run.setEnabled(True)
