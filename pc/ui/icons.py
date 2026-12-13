"""Small vector icons painted with QPainter.

Keeping the icons in code means the .exe does not depend on external asset
files, DPI changes stay crisp, and the visual language is consistent. The
paths below are original iPhoneBridge drawings.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

from .theme import Palette

DESIGN = 24.0


def _pen(color: str, width: float = 1.8) -> QPen:
    pen = QPen(QColor(color), width)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def _draw(painter: QPainter, name: str, color: str) -> None:
    painter.setPen(_pen(color))
    painter.setBrush(Qt.NoBrush)

    if name == "home":
        painter.drawPolyline(
            [QPointF(3.5, 11), QPointF(12, 3.5), QPointF(20.5, 11)]
        )
        painter.drawRoundedRect(QRectF(5.5, 10, 13, 10.5), 2, 2)
        painter.drawRoundedRect(QRectF(10.2, 15.2, 3.6, 5.3), 1, 1)
    elif name == "keyboard":
        painter.drawRoundedRect(QRectF(2.5, 6.5, 19, 11.5), 2.5, 2.5)
        for row, count in ((9.4, 4), (12.2, 5)):
            start = 12.0 - (count - 1) * 1.6
            for index in range(count):
                painter.drawPoint(QPointF(start + index * 3.2, row))
        painter.drawLine(7.5, 15.2, 16.5, 15.2)
    elif name == "video":
        painter.drawRoundedRect(QRectF(2.5, 5.5, 19, 13), 3, 3)
        path = QPainterPath()
        path.moveTo(10.2, 9.2)
        path.lineTo(10.2, 14.8)
        path.lineTo(15.2, 12.0)
        path.closeSubpath()
        painter.setBrush(QColor(color))
        painter.drawPath(path)
    elif name == "display":
        painter.drawRoundedRect(QRectF(3, 4.5, 18, 12), 2.5, 2.5)
        painter.drawLine(12, 16.5, 12, 20)
        painter.drawLine(8.5, 20, 15.5, 20)
    elif name == "connection":
        painter.drawRoundedRect(QRectF(8.4, 3.2, 7.2, 8), 2.2, 2.2)
        painter.drawLine(10.5, 3.2, 10.5, 1.2)
        painter.drawLine(13.5, 3.2, 13.5, 1.2)
        painter.drawLine(12, 11.2, 12, 14.2)
        path = QPainterPath()
        path.moveTo(12, 14.2)
        path.cubicTo(12, 17.4, 8.2, 16.6, 8.2, 19.2)
        path.cubicTo(8.2, 21.1, 9.6, 22.2, 12, 22.2)
        painter.drawPath(path)
    elif name == "performance":
        painter.drawLine(4, 20, 20, 20)
        painter.drawRoundedRect(QRectF(5.2, 12.5, 3.1, 6.5), 1, 1)
        painter.drawRoundedRect(QRectF(10.4, 8.5, 3.1, 10.5), 1, 1)
        painter.drawRoundedRect(QRectF(15.6, 4.5, 3.1, 14.5), 1, 1)
    elif name == "settings":
        painter.drawEllipse(QPointF(12, 12), 3.4, 3.4)
        painter.drawEllipse(QPointF(12, 12), 7.2, 7.2)
        for index in range(8):
            angle = math.radians(index * 45)
            inner = QPointF(12 + math.cos(angle) * 7.4, 12 + math.sin(angle) * 7.4)
            outer = QPointF(12 + math.cos(angle) * 9.6, 12 + math.sin(angle) * 9.6)
            painter.drawLine(inner, outer)
    elif name == "refresh":
        painter.drawArc(QRectF(5, 5, 14, 14), 40 * 16, 280 * 16)
        painter.drawPolyline(
            [QPointF(16.4, 3.6), QPointF(19.2, 6.4), QPointF(15.6, 7.4)]
        )
    elif name == "search":
        painter.drawEllipse(QPointF(10.6, 10.6), 6.1, 6.1)
        painter.drawLine(15.2, 15.2, 19.8, 19.8)
    elif name == "power":
        painter.drawArc(QRectF(4.5, 4.5, 15, 15), 300 * 16, 300 * 16)
        painter.drawLine(12, 3.2, 12, 11.2)
    elif name == "stop":
        painter.drawRoundedRect(QRectF(7, 7, 10, 10), 2, 2)
    elif name == "key":
        painter.drawEllipse(QPointF(8.2, 8.2), 3.1, 3.1)
        painter.drawLine(10.5, 10.5, 19.6, 19.6)
        painter.drawLine(16.2, 16.2, 18.4, 14.0)
        painter.drawLine(18.6, 18.6, 20.4, 16.8)
    elif name == "fullscreen":
        painter.drawPolyline(
            [QPointF(4, 9), QPointF(4, 4), QPointF(9, 4)]
        )
        painter.drawPolyline(
            [QPointF(15, 4), QPointF(20, 4), QPointF(20, 9)]
        )
        painter.drawPolyline(
            [QPointF(20, 15), QPointF(20, 20), QPointF(15, 20)]
        )
        painter.drawPolyline(
            [QPointF(9, 20), QPointF(4, 20), QPointF(4, 15)]
        )
    elif name == "snapshot":
        painter.drawRoundedRect(QRectF(3, 7, 18, 13), 2.5, 2.5)
        painter.drawRoundedRect(QRectF(9, 4.2, 6, 3), 1.2, 1.2)
        painter.drawEllipse(QPointF(12, 13.5), 3.4, 3.4)
    elif name == "folder":
        path = QPainterPath()
        path.moveTo(3, 6.5)
        path.lineTo(9.5, 6.5)
        path.lineTo(11.3, 8.6)
        path.lineTo(21, 8.6)
        path.lineTo(21, 19)
        path.lineTo(3, 19)
        path.closeSubpath()
        painter.drawPath(path)
    elif name == "copy":
        painter.drawRoundedRect(QRectF(8, 8, 12, 12), 2, 2)
        painter.drawPolyline(
            [QPointF(16, 8), QPointF(16, 4), QPointF(4, 4), QPointF(4, 16), QPointF(8, 16)]
        )
    elif name == "trash":
        painter.drawLine(4, 7, 20, 7)
        painter.drawPolyline(
            [QPointF(9, 7), QPointF(9, 4), QPointF(15, 4), QPointF(15, 7)]
        )
        painter.drawRoundedRect(QRectF(6, 7, 12, 13), 2, 2)
        painter.drawLine(10, 11, 10, 16)
        painter.drawLine(14, 11, 14, 16)
    elif name == "check":
        painter.drawPolyline(
            [QPointF(4.5, 12.5), QPointF(9.5, 17.5), QPointF(19.5, 6.5)]
        )
    elif name == "warning":
        path = QPainterPath()
        path.moveTo(12, 3.5)
        path.lineTo(21, 20)
        path.lineTo(3, 20)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(12, 9, 12, 14)
        painter.drawPoint(QPointF(12, 17))
    elif name == "wifi":
        for radius in (4.2, 7.6, 11.0):
            rect = QRectF(12 - radius, 15 - radius, radius * 2, radius * 2)
            painter.drawArc(rect, 45 * 16, 90 * 16)
        painter.setBrush(QColor(color))
        painter.drawEllipse(QPointF(12, 16.4), 1.2, 1.2)
    elif name == "usb":
        painter.drawLine(3, 12, 21, 12)
        painter.drawEllipse(QPointF(7, 12), 1.8, 1.8)
        painter.drawRect(QRectF(14.5, 10.3, 3.4, 3.4))
        path = QPainterPath()
        path.moveTo(20, 9.4)
        path.lineTo(22, 12)
        path.lineTo(20, 14.6)
        path.closeSubpath()
        painter.setBrush(QColor(color))
        painter.drawPath(path)
        painter.drawLine(11.5, 12, 11.5, 7.2)
        painter.drawLine(10.2, 7.2, 12.8, 7.2)
    elif name == "iphone":
        painter.drawRoundedRect(QRectF(6.5, 2.2, 11, 19.6), 2.6, 2.6)
        painter.drawLine(10, 4.4, 14, 4.4)
        painter.drawPoint(QPointF(12, 19.2))
    elif name == "info":
        painter.drawEllipse(QPointF(12, 12), 8.6, 8.6)
        painter.drawLine(12, 11, 12, 16.5)
        painter.drawPoint(QPointF(12, 7.8))
    elif name == "link":
        painter.drawRoundedRect(QRectF(2.8, 9, 9.4, 6), 3, 3)
        painter.drawRoundedRect(QRectF(11.8, 9, 9.4, 6), 3, 3)
        painter.drawLine(9, 12, 15, 12)
    elif name == "play":
        path = QPainterPath()
        path.moveTo(8, 5.5)
        path.lineTo(19, 12)
        path.lineTo(8, 18.5)
        path.closeSubpath()
        painter.setBrush(QColor(color))
        painter.drawPath(path)
    elif name == "window":
        painter.drawRoundedRect(QRectF(3.5, 5, 17, 14), 2, 2)
        painter.drawLine(3.5, 9, 20.5, 9)
    elif name == "chevron":
        painter.drawPolyline(
            [QPointF(7, 10), QPointF(12, 15), QPointF(17, 10)]
        )
    else:  # fallback: a neutral dot so nothing disappears
        painter.setBrush(QColor(color))
        painter.drawEllipse(QPointF(12, 12), 3.2, 3.2)


def make_pixmap(name: str, color: str = Palette.muted, size: int = 20) -> QPixmap:
    dpr = 2
    pixmap = QPixmap(size * dpr, size * dpr)
    pixmap.fill(Qt.transparent)
    pixmap.setDevicePixelRatio(dpr)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.scale(size * dpr / DESIGN, size * dpr / DESIGN)
    _draw(painter, name, color)
    painter.end()
    return pixmap


def make_icon(name: str, color: str = Palette.muted, size: int = 20) -> QIcon:
    return QIcon(make_pixmap(name, color, size))


class LogoMark:
    """Paints the iPhoneBridge mark (wine tile + phone + bridge arc)."""

    @staticmethod
    def draw(painter: QPainter, rect: QRectF) -> None:
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        radius = rect.width() * 0.28
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0.0, QColor("#B3325A"))
        gradient.setColorAt(0.55, QColor("#8C2341"))
        gradient.setColorAt(1.0, QColor("#54132A"))
        painter.setPen(Qt.NoPen)
        painter.setBrush(gradient)
        painter.drawRoundedRect(rect, radius, radius)

        # Soft inner highlight.
        painter.setPen(QPen(QColor(255, 255, 255, 28), 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), radius, radius)

        unit = rect.width() / 36.0
        phone = QRectF(rect.left() + 11 * unit, rect.top() + 8 * unit, 14 * unit, 20 * unit)
        pen = QPen(QColor("#FFFFFF"), max(1.4, 1.7 * unit))
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(phone, 3 * unit, 3 * unit)
        painter.drawLine(
            QPointF(phone.left() + 4 * unit, phone.top() + 2.4 * unit),
            QPointF(phone.right() - 4 * unit, phone.top() + 2.4 * unit),
        )

        # Bridge arc under the phone.
        arc_pen = QPen(QColor(255, 255, 255, 205), max(1.2, 1.4 * unit))
        arc_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(arc_pen)
        painter.setBrush(Qt.NoBrush)
        path = QPainterPath()
        path.moveTo(rect.left() + 7 * unit, rect.top() + 26 * unit)
        path.cubicTo(
            rect.left() + 12 * unit,
            rect.top() + 21 * unit,
            rect.left() + 24 * unit,
            rect.top() + 21 * unit,
            rect.left() + 29 * unit,
            rect.top() + 26 * unit,
        )
        painter.drawPath(path)
        painter.restore()


def logo_pixmap(size: int = 36) -> QPixmap:
    dpr = 2
    pixmap = QPixmap(size * dpr, size * dpr)
    pixmap.fill(Qt.transparent)
    pixmap.setDevicePixelRatio(dpr)
    painter = QPainter(pixmap)
    LogoMark.draw(painter, QRectF(0, 0, size, size))
    painter.end()
    return pixmap


def logo_icon(size: int = 64) -> QIcon:
    return QIcon(logo_pixmap(size))


def icon_size(size: int = 20) -> QSize:
    return QSize(size, size)
