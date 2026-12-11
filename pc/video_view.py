from __future__ import annotations

import time

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QImage, QPainter
from PySide6.QtWidgets import QWidget


class VideoView(QWidget):
    """Shows decoded frames and, in control mode, turns the PC mouse/keyboard
    into relative pointer + key events for the iPhone.

    Control mode is a "captured" mode: the PC cursor is hidden and recentered
    constantly so that relative movement is sent to the iPhone. Press F8 to
    enter/leave it.
    """

    control_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image: QImage | None = None
        self._input = None
        self._control = False
        self._sensitivity = 1.0
        self._mask = 0
        self._last_toggle = 0.0

        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(360, 640)
        self.setStyleSheet("background: #0b0b0f;")

    # ---- public API -----------------------------------------------------
    def set_frame(self, image: QImage) -> None:
        self._image = image
        self.update()

    def set_input(self, esp) -> None:
        self._input = esp

    def set_sensitivity(self, value: float) -> None:
        self._sensitivity = max(0.1, float(value))

    @property
    def control_enabled(self) -> bool:
        return self._control

    def toggle_control(self) -> None:
        # F8 can arrive twice (window shortcut + the view's key handler while
        # the keyboard is grabbed); ignore duplicates within 250 ms.
        now = time.monotonic()
        if now - self._last_toggle < 0.25:
            return
        self._last_toggle = now
        self.set_control(not self._control)

    def set_control(self, enabled: bool) -> None:
        if enabled == self._control:
            return
        self._control = enabled

        if enabled:
            self.setCursor(Qt.BlankCursor)
            self.setFocus()
            self.grabMouse()
            self.grabKeyboard()
            self._recenter()
        else:
            self.releaseMouse()
            self.releaseKeyboard()
            self.unsetCursor()
            self._release_buttons()

        self.control_changed.emit(enabled)

    # ---- painting -------------------------------------------------------
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#0b0b0f"))

        if self._image is None:
            painter.setPen(QColor("#8a8a99"))
            painter.drawText(self.rect(), Qt.AlignCenter, "Sin vídeo")
            return

        scaled = self._image.size().scaled(self.size(), Qt.KeepAspectRatio)
        x = (self.width() - scaled.width()) // 2
        y = (self.height() - scaled.height()) // 2
        painter.drawImage(QRect(x, y, scaled.width(), scaled.height()), self._image)

    # ---- input ----------------------------------------------------------
    def _recenter(self) -> None:
        QCursor.setPos(self.mapToGlobal(self.rect().center()))

    def _release_buttons(self) -> None:
        if self._input is not None and self._mask:
            self._mask = 0
            self._input.buttons(0)

    def mouseMoveEvent(self, event) -> None:
        if not self._control or self._input is None:
            return

        center = self.mapToGlobal(self.rect().center())
        pos = QCursor.pos()
        dx = int((pos.x() - center.x()) * self._sensitivity)
        dy = int((pos.y() - center.y()) * self._sensitivity)

        if dx or dy:
            self._input.move(dx, dy)
            self._recenter()

    def mousePressEvent(self, event) -> None:
        if not self._control or self._input is None:
            return
        if event.button() == Qt.LeftButton:
            self._mask |= 1
        elif event.button() == Qt.RightButton:
            self._mask |= 2
        elif event.button() == Qt.MiddleButton:
            self._mask |= 4
        self._input.buttons(self._mask)

    def mouseReleaseEvent(self, event) -> None:
        if not self._control or self._input is None:
            return
        if event.button() == Qt.LeftButton:
            self._mask &= ~1
        elif event.button() == Qt.RightButton:
            self._mask &= ~2
        elif event.button() == Qt.MiddleButton:
            self._mask &= ~4
        self._input.buttons(self._mask)

    def wheelEvent(self, event) -> None:
        if not self._control or self._input is None:
            return
        steps = event.angleDelta().y() / 120.0
        if steps:
            self._input.scroll(1 if steps > 0 else -1)

    def keyPressEvent(self, event) -> None:
        # Safety net: while the mouse/keyboard are grabbed the window shortcut
        # may not fire, and the user must always be able to leave control mode.
        if event.key() == Qt.Key_F8:
            self.toggle_control()
            return

        if not self._control or self._input is None:
            super().keyPressEvent(event)
            return

        special = {
            Qt.Key_Return: "ENTER",
            Qt.Key_Enter: "ENTER",
            Qt.Key_Backspace: "BACKSPACE",
            Qt.Key_Tab: "TAB",
            Qt.Key_Escape: "ESC",
            Qt.Key_Up: "UP",
            Qt.Key_Down: "DOWN",
            Qt.Key_Left: "LEFT",
            Qt.Key_Right: "RIGHT",
            Qt.Key_Delete: "DELETE",
        }
        if event.key() in special:
            if not event.isAutoRepeat():
                self._input.special_key(special[event.key()])
            return

        text = event.text()
        if text and text.isprintable():
            self._input.type_text(text)

    def keyReleaseEvent(self, event) -> None:
        super().keyReleaseEvent(event)
