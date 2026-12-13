"""Generates the iPhoneBridge application icon.

Run with the project venv:  python scripts/make_icon.py
Outputs:
  assets/iPhoneBridge.png   256x256 preview
  assets/iPhoneBridge.ico   multi-size Windows icon (16..256)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SIZES = (16, 24, 32, 48, 64, 128, 256)

BG_TOP = QColor("#1A1017")
BG_BOTTOM = QColor("#08080A")
ACCENT = QColor("#B3325A")
ACCENT_DARK = QColor("#8C2341")
WHITE = QColor("#F5F1F3")
MUTED = QColor("#6F656C")


def _draw(size: int) -> QImage:
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)

    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.TextAntialiasing, True)

    s = float(size)
    pad = s * 0.04
    radius = s * 0.22

    # Rounded app tile.
    tile = QRectF(pad, pad, s - 2 * pad, s - 2 * pad)
    gradient = QLinearGradient(tile.topLeft(), tile.bottomRight())
    gradient.setColorAt(0.0, BG_TOP)
    gradient.setColorAt(1.0, BG_BOTTOM)
    painter.setPen(Qt.NoPen)
    painter.setBrush(gradient)
    painter.drawRoundedRect(tile, radius, radius)

    # Subtle accent glow arc.
    painter.setBrush(Qt.NoBrush)
    pen = QPen(QColor(179, 50, 90, 80), max(1.0, s * 0.02))
    painter.setPen(pen)
    painter.drawArc(
        QRectF(pad + s * 0.06, pad + s * 0.06, s * 0.88, s * 0.88),
        20 * 16,
        140 * 16,
    )

    # iPhone body (left).
    phone_w = s * 0.30
    phone_h = s * 0.54
    phone_x = s * 0.16
    phone_y = s * 0.23
    phone = QRectF(phone_x, phone_y, phone_w, phone_h)
    painter.setPen(QPen(WHITE, max(1.0, s * 0.024)))
    painter.setBrush(QColor(255, 255, 255, 18))
    painter.drawRoundedRect(phone, s * 0.055, s * 0.055)

    # Screen inside the phone.
    screen = phone.adjusted(s * 0.025, s * 0.035, -s * 0.025, -s * 0.035)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(179, 50, 90, 52))
    painter.drawRoundedRect(screen, s * 0.02, s * 0.02)

    # Monitor body (right).
    mon_w = s * 0.34
    mon_h = s * 0.23
    mon_x = s * 0.50
    mon_y = s * 0.34
    monitor = QRectF(mon_x, mon_y, mon_w, mon_h)
    painter.setPen(QPen(WHITE, max(1.0, s * 0.024)))
    painter.setBrush(QColor(255, 255, 255, 18))
    painter.drawRoundedRect(monitor, s * 0.025, s * 0.025)

    # Monitor stand.
    stand_top = mon_y + mon_h
    painter.setPen(QPen(WHITE, max(1.0, s * 0.022)))
    painter.drawLine(
        QPointF(mon_x + mon_w * 0.5, stand_top),
        QPointF(mon_x + mon_w * 0.5, stand_top + s * 0.05),
    )
    painter.drawLine(
        QPointF(mon_x + mon_w * 0.32, stand_top + s * 0.055),
        QPointF(mon_x + mon_w * 0.68, stand_top + s * 0.055),
    )

    # Bridge / signal between phone and monitor.
    path = QPainterPath()
    start = QPointF(phone_x + phone_w + s * 0.01, phone_y + phone_h * 0.30)
    end = QPointF(mon_x - s * 0.01, mon_y + mon_h * 0.50)
    path.moveTo(start)
    path.cubicTo(
        QPointF(start.x() + s * 0.08, start.y() - s * 0.10),
        QPointF(end.x() - s * 0.08, end.y() + s * 0.10),
        end,
    )
    painter.setPen(QPen(ACCENT, max(1.2, s * 0.028), Qt.SolidLine, Qt.RoundCap))
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(path)

    # Arrow head at the monitor end.
    arrow = QPainterPath()
    ax, ay = end.x(), end.y()
    arrow.moveTo(ax, ay)
    arrow.lineTo(ax - s * 0.05, ay - s * 0.035)
    arrow.lineTo(ax - s * 0.05, ay + s * 0.035)
    arrow.closeSubpath()
    painter.setPen(Qt.NoPen)
    painter.setBrush(ACCENT)
    painter.drawPath(arrow)

    # Signal dots above the bridge.
    painter.setBrush(ACCENT_DARK)
    for i, radius in enumerate((s * 0.012, s * 0.016, s * 0.020)):
        cx = phone_x + phone_w + s * (0.06 + i * 0.045)
        cy = phone_y + phone_h * 0.12 - s * 0.02 * i
        painter.drawEllipse(QPointF(cx, cy), radius, radius)

    painter.end()
    return image


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])  # noqa: F841
    ASSETS.mkdir(parents=True, exist_ok=True)

    images = {}
    for size in SIZES:
        images[size] = _draw(size)

    preview = ROOT / "assets" / "iPhoneBridge.png"
    if not images[256].save(str(preview), "PNG"):
        raise SystemExit("no se pudo guardar el PNG del icono")

    appstore = _draw(1024)
    appstore_path = ROOT / "assets" / "iPhoneBridge-1024.png"
    if not appstore.save(str(appstore_path), "PNG"):
        raise SystemExit("no se pudo guardar el icono 1024 para iOS")

    ico = ROOT / "assets" / "iPhoneBridge.ico"
    ico_image = images[256]
    if not ico_image.save(str(ico), "ICO"):
        raise SystemExit("no se pudo guardar el ICO del icono")

    # Qt writes a single-size ICO; Pillow packs every size Windows expects.
    try:
        from PIL import Image

        largest = Image.open(preview).convert("RGBA")
        largest.save(
            ico,
            format="ICO",
            sizes=[(s, s) for s in SIZES],
        )
    except Exception as exc:  # pragma: no cover - Pillow is a build dependency
        print(f"aviso: no se pudo empaquetar el ICO multi-tamano: {exc}")

    print(f"icono: {ico}")
    print(f"preview: {preview}")
    print(f"iOS 1024: {appstore_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
