"""Reusable visual components for the iPhoneBridge desktop UI."""

from __future__ import annotations

from collections import deque

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .icons import make_pixmap
from .theme import PILL_COLORS, Palette

KIND_COLORS = {
    "idle": Palette.faint,
    "busy": Palette.warn,
    "ok": Palette.ok,
    "error": Palette.danger,
}


def make_button(
    text: str,
    kind: str = "",
    icon_name: str | None = None,
    icon_color: str | None = None,
) -> QPushButton:
    button = QPushButton(text)
    button.setCursor(Qt.PointingHandCursor)
    if kind:
        button.setProperty("kind", kind)
    if icon_name:
        from .icons import make_icon

        button.setIcon(make_icon(icon_name, icon_color or Palette.muted, 18))
        button.setIconSize(QSize(18, 18))
    return button


class Card(QFrame):
    """Rounded surface with an optional title row."""

    def __init__(
        self,
        title: str = "",
        subtitle: str = "",
        action: QWidget | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(18, 16, 18, 16)
        self.body.setSpacing(12)
        self._title_label: QLabel | None = None
        self._subtitle_label: QLabel | None = None
        if title:
            self.add_header(title, subtitle, action)

    def add_header(self, title: str, subtitle: str = "", action: QWidget | None = None):
        row = QHBoxLayout()
        row.setSpacing(10)
        column = QVBoxLayout()
        column.setSpacing(2)
        self._title_label = QLabel(title)
        self._title_label.setObjectName("CardTitle")
        column.addWidget(self._title_label)
        self._subtitle_label = QLabel(subtitle)
        self._subtitle_label.setObjectName("CardHint")
        self._subtitle_label.setWordWrap(True)
        self._subtitle_label.setVisible(bool(subtitle))
        column.addWidget(self._subtitle_label)
        row.addLayout(column, 1)
        if action is not None:
            row.addWidget(action, 0, Qt.AlignTop)
        self.body.addLayout(row)
        return row

    def set_subtitle(self, text: str) -> None:
        if self._subtitle_label is not None:
            self._subtitle_label.setText(text)
            self._subtitle_label.setVisible(bool(text))

    def add(self, widget: QWidget, stretch: int = 0):
        self.body.addWidget(widget, stretch)
        return widget

    def addWidget(self, widget: QWidget, stretch: int = 0, alignment=None):
        if alignment is None:
            self.body.addWidget(widget, stretch)
        else:
            self.body.addWidget(widget, stretch, alignment)
        return widget

    def add_layout(self, layout):
        self.body.addLayout(layout)
        return layout

    def addStretch(self, stretch: int = 1) -> None:
        self.body.addStretch(stretch)


class Divider(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Divider")
        self.setFixedHeight(1)


class StatusDot(QWidget):
    def __init__(self, kind: str = "idle", size: int = 10, parent=None) -> None:
        super().__init__(parent)
        self._kind = kind
        self._size = size
        self.setFixedSize(size + 6, size + 6)

    def set_kind(self, kind: str) -> None:
        if kind != self._kind:
            self._kind = kind
            self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        color = QColor(KIND_COLORS.get(self._kind, Palette.faint))
        center = QPointF(self.width() / 2, self.height() / 2)
        glow = QColor(color)
        glow.setAlpha(45)
        painter.setPen(Qt.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(center, self._size / 2 + 3, self._size / 2 + 3)
        painter.setBrush(color)
        painter.drawEllipse(center, self._size / 2, self._size / 2)


class StatusPill(QWidget):
    """Small rounded state badge painted by hand (no fake widgets)."""

    def __init__(self, text: str = "Sin conectar", kind: str = "idle", parent=None):
        super().__init__(parent)
        self._text = text
        self._kind = kind
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setFixedHeight(32)
        self.setMinimumWidth(132)

    def set_state(self, text: str, kind: str = "idle") -> None:
        self._text = text
        self._kind = kind
        self.adjustSize()
        self.update()

    def sizeHint(self) -> QSize:
        width = self.fontMetrics().horizontalAdvance(self._text) + 46
        return QSize(max(132, width), 32)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        bg, border, accent = PILL_COLORS.get(self._kind, PILL_COLORS["idle"])
        painter.setPen(QPen(QColor(border), 1))
        painter.setBrush(QColor(bg))
        painter.drawRoundedRect(rect, 16, 16)

        color = QColor(accent)
        glow = QColor(color)
        glow.setAlpha(45)
        center = QPointF(18, rect.center().y())
        painter.setPen(Qt.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(center, 7, 7)
        painter.setBrush(color)
        painter.drawEllipse(center, 3.6, 3.6)

        painter.setPen(QColor("#EDE8EB"))
        font = QFont(self.font())
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        text_rect = rect.adjusted(32, 0, -12, 0)
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, self._text)


class StatusLine(QWidget):
    """Dot + a fixed title + a live detail label."""

    def __init__(self, title: str, detail: str = "—", parent=None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        self.dot = StatusDot()
        self.title = QLabel(title)
        self.title.setObjectName("Value")
        self.detail = QLabel(detail)
        self.detail.setObjectName("Muted")
        self.detail.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.detail.setWordWrap(False)
        layout.addWidget(self.dot, 0, Qt.AlignVCenter)
        layout.addWidget(self.title, 0, Qt.AlignVCenter)
        layout.addStretch(1)
        layout.addWidget(self.detail, 0, Qt.AlignVCenter)

    def set_state(self, detail: str, kind: str = "idle") -> None:
        self.detail.setText(detail)
        self.dot.set_kind(kind)


class SummaryCard(QFrame):
    """Connection summary shown at the bottom of the sidebar."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Inset")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 11, 13, 11)
        layout.setSpacing(3)
        self.line = StatusLine("iPhone", "Sin conectar")
        layout.addWidget(self.line)
        self.detail = QLabel("Conecta el cable o usa Wi-Fi")
        self.detail.setObjectName("Faint")
        self.detail.setWordWrap(True)
        layout.addWidget(self.detail)

    def set_state(self, title: str, detail: str, kind: str = "idle") -> None:
        self.line.title.setText(title)
        self.line.set_state("", kind)
        self.detail.setText(detail)


class NavButton(QPushButton):
    def __init__(self, text: str, icon_name: str, parent=None) -> None:
        super().__init__(text, parent)
        self.setObjectName("NavButton")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(42)
        self.setIconSize(QSize(19, 19))
        self._icon_name = icon_name
        self._refresh_icon(False)
        self.toggled.connect(self._refresh_icon)

    def _refresh_icon(self, checked: bool) -> None:
        from .icons import make_icon

        color = Palette.crimson if checked else Palette.muted
        self.setIcon(make_icon(self._icon_name, color, 19))


class MetricCard(Card):
    def __init__(self, caption: str, value: str = "—", hint: str = "", parent=None):
        super().__init__(parent=parent)
        self.setMinimumHeight(108)
        self.body.setSpacing(3)
        self._caption = QLabel(caption.upper())
        self._caption.setObjectName("MetricCaption")
        self.value = QLabel(value)
        self.value.setObjectName("MetricValue")
        self.value.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._hint = QLabel(hint)
        self._hint.setObjectName("CardHint")
        self._hint.setWordWrap(True)
        self._hint.setVisible(bool(hint))
        self.body.addWidget(self._caption)
        self.body.addWidget(self.value)
        self.body.addWidget(self._hint)
        self.body.addStretch(1)

    def set_value(self, text: str, hint: str | None = None, color: str | None = None):
        self.value.setText(text)
        if hint is not None:
            self._hint.setText(hint)
            self._hint.setVisible(bool(hint))
        if color:
            self.value.setStyleSheet(f"color:{color};")


class Sparkline(QWidget):
    """Tiny real-data chart used by the performance page."""

    def __init__(
        self,
        color: str = Palette.crimson,
        max_points: int = 140,
        fixed_max: float | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._color = color
        self._values: deque[float] = deque(maxlen=max_points)
        self._fixed_max = fixed_max
        self.setMinimumHeight(92)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def push(self, value: float) -> None:
        self._values.append(max(0.0, float(value)))
        self.update()

    def clear(self) -> None:
        self._values.clear()
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(2, 4, -2, -2)
        grid = QPen(QColor("#202028"), 1)
        painter.setPen(grid)
        for index in range(1, 4):
            y = rect.top() + rect.height() * index / 4
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))

        if len(self._values) < 2:
            painter.setPen(QColor(Palette.faint))
            painter.drawText(rect, Qt.AlignCenter, "Recolectando datos…")
            return

        values = list(self._values)
        top = self._fixed_max or max(values) or 1.0
        top = max(top, 1.0) * 1.12
        step = rect.width() / max(1, len(values) - 1)
        points = [
            QPointF(rect.left() + index * step, rect.bottom() - (value / top) * rect.height())
            for index, value in enumerate(values)
        ]

        fill = QPainterPath()
        fill.moveTo(points[0].x(), rect.bottom())
        fill.lineTo(points[0])
        for point in points[1:]:
            fill.lineTo(point)
        fill.lineTo(points[-1].x(), rect.bottom())
        fill.closeSubpath()
        gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        color = QColor(self._color)
        transparent = QColor(color)
        transparent.setAlpha(8)
        strong = QColor(color)
        strong.setAlpha(90)
        gradient.setColorAt(0.0, strong)
        gradient.setColorAt(1.0, transparent)
        painter.setPen(Qt.NoPen)
        painter.setBrush(gradient)
        painter.drawPath(fill)

        path = QPainterPath(points[0])
        for point in points[1:]:
            path.lineTo(point)
        painter.setPen(QPen(color, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)

        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        painter.drawEllipse(points[-1], 3.2, 3.2)


class PreviewSurface(QWidget):
    """Rounded preview of the latest decoded frame (Home page)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._image = None
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_image(self, image) -> None:
        self._image = image
        self.update()

    def clear(self) -> None:
        self._image = None
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 13, 13)
        painter.fillPath(path, QColor("#0A0A0E"))

        if self._image is not None and not self._image.isNull():
            painter.save()
            painter.setClipPath(path)
            scaled = self._image.size().scaled(
                self.size(), Qt.KeepAspectRatio
            )
            target = QRectF(
                (self.width() - scaled.width()) / 2,
                (self.height() - scaled.height()) / 2,
                scaled.width(),
                scaled.height(),
            )
            painter.drawImage(target, self._image)
            painter.restore()
        else:
            icon = make_pixmap("video", Palette.faint, 38)
            painter.drawPixmap(
                int(self.width() / 2 - 19), int(self.height() / 2 - 38), icon
            )
            painter.setPen(QColor(Palette.muted))
            font = QFont(self.font())
            font.setPointSize(11)
            painter.setFont(font)
            painter.drawText(
                QRectF(0, self.height() / 2 - 2, self.width(), 24),
                Qt.AlignHCenter | Qt.AlignTop,
                "Esperando vídeo del iPhone",
            )
            painter.setPen(QColor(Palette.faint))
            font.setPointSize(9)
            painter.setFont(font)
            painter.drawText(
                QRectF(0, self.height() / 2 + 22, self.width(), 20),
                Qt.AlignHCenter | Qt.AlignTop,
                "Inicia la transmisión en la app del iPhone",
            )

        painter.setPen(QPen(QColor("#26262F"), 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)


class InfoRow(QWidget):
    """Key/value row. ``value`` is a real QLabel other code can update."""

    def __init__(self, caption: str, value: str = "—", parent=None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(10)
        self.caption = QLabel(caption)
        self.caption.setObjectName("Muted")
        self.value = QLabel(value)
        self.value.setObjectName("Value")
        self.value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.value.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.caption)
        layout.addStretch(1)
        layout.addWidget(self.value)

    def set_value(self, text: str) -> None:
        self.value.setText(text)


class Field(QWidget):
    def __init__(self, caption: str, widget: QWidget, hint: str = "", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        self.caption = QLabel(caption)
        self.caption.setObjectName("SectionLabel")
        self.widget = widget
        layout.addWidget(self.caption)
        layout.addWidget(widget)
        self.hint = QLabel(hint)
        self.hint.setObjectName("Faint")
        self.hint.setWordWrap(True)
        self.hint.setVisible(bool(hint))
        layout.addWidget(self.hint)


class Notice(QFrame):
    def __init__(self, title: str, text: str, icon: str = "info", parent=None):
        super().__init__(parent)
        self.setObjectName("Inset")
        outer = QHBoxLayout(self)
        outer.setContentsMargins(13, 11, 13, 11)
        outer.setSpacing(11)
        self.icon = QLabel()
        self.icon.setPixmap(make_pixmap(icon, Palette.crimson, 18))
        self.icon.setFixedWidth(20)
        outer.addWidget(self.icon, 0, Qt.AlignTop)
        column = QVBoxLayout()
        column.setSpacing(2)
        self.title = QLabel(title)
        self.title.setStyleSheet("font-weight:600;color:#EADFE3;")
        self.text = QLabel(text)
        self.text.setObjectName("Muted")
        self.text.setWordWrap(True)
        column.addWidget(self.title)
        column.addWidget(self.text)
        outer.addLayout(column, 1)

    def set_text(self, text: str) -> None:
        self.text.setText(text)


def vspace(height: int) -> QWidget:
    spacer = QWidget()
    spacer.setFixedHeight(height)
    return spacer
