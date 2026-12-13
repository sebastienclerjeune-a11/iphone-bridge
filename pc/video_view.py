from __future__ import annotations

import contextlib
import time

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

# Qt keys that do not produce printable text but map to HID usages.
_SPECIAL_KEYS: dict[int, str] = {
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
    Qt.Key_Space: "SPACE",
    Qt.Key_Home: "HOME",
    Qt.Key_End: "END",
    Qt.Key_PageUp: "PAGEUP",
    Qt.Key_PageDown: "PAGEDOWN",
    Qt.Key_Insert: "INSERT",
}
for _i in range(1, 13):
    _SPECIAL_KEYS[getattr(Qt, f"Key_F{_i}")] = f"F{_i}"


class VideoView(QWidget):
    """Shows decoded frames and turns the PC mouse/keyboard into iPhone input.

    Two input styles are supported:

    * **Absolute** (USB HID): the PC cursor is the iPhone finger. Moving over
      the video moves a pointer, pressing touches there, dragging drags and
      the wheel swipes. The PC cursor stays visible, like a remote desktop.
    * **Relative** (ESP32 fallback): a captured mode that hides and recenters
      the PC cursor and sends relative movement. F8 toggles it.
    """

    control_changed = Signal(bool)
    fullscreen_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image: QImage | None = None
        self._input = None
        self._control = False
        self._absolute = False
        self._sensitivity = 1.0
        self._mask = 0
        self._last_toggle = 0.0
        self._pointer = (0.5, 0.5)
        self._inside = False
        self._dragging = False
        self._pointer_visible = True

        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(360, 640)
        self.setStyleSheet("background: #0b0b0f;")

    # ---- public API -----------------------------------------------------
    def set_frame(self, image: QImage) -> None:
        self._image = image
        self.update()

    def set_input(self, device) -> None:
        self._input = device

    def set_sensitivity(self, value: float) -> None:
        self._sensitivity = max(0.1, float(value))

    def set_pointer_visible(self, visible: bool) -> None:
        """Show or hide the drawn finger marker (presentation preference)."""
        visible = bool(visible)
        if visible != self._pointer_visible:
            self._pointer_visible = visible
            self.update()

    @property
    def pointer_visible(self) -> bool:
        return self._pointer_visible

    def current_image(self) -> QImage | None:
        """Latest decoded frame, for snapshots and fit-to-video."""
        return self._image

    def clear_frame(self) -> None:
        """Forget the last frame (for example when switching transport)."""
        self._image = None
        self.update()

    @property
    def absolute(self) -> bool:
        return self._absolute

    def set_absolute(self, enabled: bool) -> None:
        """Switch between absolute (USB) and relative (ESP32) mouse input."""
        if enabled == self._absolute:
            return
        self._absolute = enabled
        if enabled:
            if self._control:
                self.set_control(False)
            self.setCursor(Qt.ArrowCursor)
            self.setToolTip(
                "Control USB: mueve el ratón sobre el vídeo. Clic = tocar, "
                "arrastrar = deslizar, rueda = desplazar. Escribe con el teclado."
            )
        else:
            self.unsetCursor()
            self.setToolTip("")

    @property
    def control_enabled(self) -> bool:
        return self._control or self._absolute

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

    # ---- geometry -------------------------------------------------------
    def _image_rect(self) -> QRect:
        if self._image is None:
            return self.rect()
        scaled = self._image.size().scaled(self.size(), Qt.KeepAspectRatio)
        x = (self.width() - scaled.width()) // 2
        y = (self.height() - scaled.height()) // 2
        return QRect(x, y, scaled.width(), scaled.height())

    def _normalized(self, pos: QPoint) -> tuple[float, float] | None:
        rect = self._image_rect()
        if rect.width() <= 0 or rect.height() <= 0:
            return None
        nx = (pos.x() - rect.x()) / rect.width()
        ny = (pos.y() - rect.y()) / rect.height()
        if not (0.0 <= nx <= 1.0 and 0.0 <= ny <= 1.0):
            return None
        return nx, ny

    # ---- painting -------------------------------------------------------
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#0b0b0f"))

        if self._image is None:
            painter.setPen(QColor("#8a8a99"))
            painter.drawText(self.rect(), Qt.AlignCenter, "Sin vídeo")
            return

        rect = self._image_rect()
        painter.drawImage(rect, self._image)

        if self._absolute and self._inside and self._pointer_visible:
            x = rect.x() + int(self._pointer[0] * rect.width())
            y = rect.y() + int(self._pointer[1] * rect.height())
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setPen(QPen(QColor(255, 255, 255, 200), 2))
            painter.setBrush(QColor(0, 0, 0, 90))
            painter.drawEllipse(QPoint(x, y), 9, 9)

    # ---- relative (ESP32) input -----------------------------------------
    def _recenter(self) -> None:
        QCursor.setPos(self.mapToGlobal(self.rect().center()))

    def _release_buttons(self) -> None:
        if self._input is not None and self._mask:
            self._mask = 0
            self._input.buttons(0)

    def release_inputs(self) -> None:
        """Return the phone to a neutral state (no stuck finger or key)."""
        if self._input is None:
            return
        if self._dragging:
            self._dragging = False
            with contextlib.suppress(Exception):
                self._input.touch_up(*self._pointer)
        with contextlib.suppress(Exception):
            self._release_buttons()
        if hasattr(self._input, "release_all"):
            with contextlib.suppress(Exception):
                self._input.release_all()

    # ---- input events ---------------------------------------------------
    def enterEvent(self, event) -> None:
        self._inside = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._inside = False
        self.update()
        super().leaveEvent(event)

    def focusOutEvent(self, event) -> None:
        # Alt+Tab or clicking another window must never leave a finger down
        # or a modifier stuck on the iPhone.
        self.release_inputs()
        super().focusOutEvent(event)

    def hideEvent(self, event) -> None:
        self.release_inputs()
        super().hideEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._input is None:
            return

        if self._absolute:
            point = self._normalized(event.position().toPoint())
            if point is not None:
                self._pointer = point
                if self._dragging:
                    self._input.touch_move(*point)
            elif self._dragging:
                # Dragging past the edge: keep the finger at the border.
                rect = self._image_rect()
                nx = min(1.0, max(0.0, (event.position().x() - rect.x()) / rect.width()))
                ny = min(1.0, max(0.0, (event.position().y() - rect.y()) / rect.height()))
                self._pointer = (nx, ny)
                self._input.touch_move(nx, ny)
            self.update()
            return

        if not self._control:
            return

        center = self.mapToGlobal(self.rect().center())
        pos = QCursor.pos()
        dx = int((pos.x() - center.x()) * self._sensitivity)
        dy = int((pos.y() - center.y()) * self._sensitivity)

        if dx or dy:
            self._input.move(dx, dy)
            self._recenter()

    def mousePressEvent(self, event) -> None:
        if self._input is None:
            return

        if self._absolute:
            self.setFocus()
            point = self._normalized(event.position().toPoint())
            if point is None:
                return
            self._pointer = point
            if event.button() == Qt.LeftButton:
                self._dragging = True
                self._input.touch_down(*point)
            elif event.button() == Qt.RightButton:
                # iOS has no right click: use it as long-press (context menu).
                self._input.press(point[0], point[1], 0.7)
            return

        if not self._control:
            return
        if event.button() == Qt.LeftButton:
            self._mask |= 1
        elif event.button() == Qt.RightButton:
            self._mask |= 2
        elif event.button() == Qt.MiddleButton:
            self._mask |= 4
        self._input.buttons(self._mask)

    def mouseReleaseEvent(self, event) -> None:
        if self._input is None:
            return

        if self._absolute:
            if event.button() == Qt.LeftButton and self._dragging:
                self._dragging = False
                point = self._normalized(event.position().toPoint())
                self._input.touch_up(*(point or self._pointer))
            return

        if not self._control:
            return
        if event.button() == Qt.LeftButton:
            self._mask &= ~1
        elif event.button() == Qt.RightButton:
            self._mask &= ~2
        elif event.button() == Qt.MiddleButton:
            self._mask &= ~4
        self._input.buttons(self._mask)

    def wheelEvent(self, event) -> None:
        if self._input is None:
            return
        steps = event.angleDelta().y() / 120.0
        if not steps:
            return

        if self._absolute:
            point = self._normalized(event.position().toPoint()) or self._pointer
            self._pointer = point
            # Wheel up (positive) pulls the content down, like dragging down.
            self._input.scroll(point[0], point[1], 1 if steps > 0 else -1)
            return

        if self._control:
            self._input.scroll(1 if steps > 0 else -1)

    def keyPressEvent(self, event) -> None:
        # While the user is controlling the iPhone, F11 belongs to iOS (for
        # example Safari or a text editor). Fullscreen is Ctrl+F11 then.
        sending_to_device = self._input is not None and (
            self._control or self._absolute
        )
        if event.key() == Qt.Key_F11 and not sending_to_device:
            if not event.isAutoRepeat():
                self.fullscreen_requested.emit()
            event.accept()
            return

        # Safety net: while the mouse/keyboard are grabbed the window shortcut
        # may not fire, and the user must always be able to leave control mode.
        if event.key() == Qt.Key_F8 and not self._absolute:
            # Auto-repeat must not toggle control on and off dozens of times.
            if not event.isAutoRepeat():
                self.toggle_control()
            return

        if self._input is None or not (self._control or self._absolute):
            super().keyPressEvent(event)
            return

        modifiers = event.modifiers()
        command = modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)

        # Shortcuts are atomic: holding Ctrl+C must not fire the combo 30
        # times per second. Plain keys (Backspace, arrows, letters) do repeat,
        # just like on a real keyboard.
        if event.isAutoRepeat() and command:
            event.accept()
            return

        # Ctrl/Alt/Command shortcuts must reach the iPhone as a real combo
        # (Ctrl+C, Alt+Tab…), not as the raw control character Qt reports.
        if command:
            token = self._key_token(event)
            mods = self._modifier_names(modifiers)
            if token and mods and hasattr(self._input, "combo"):
                self._input.combo([*mods, token])
            event.accept()
            return

        special = _SPECIAL_KEYS.get(event.key())
        if special is not None:
            if modifiers & Qt.ShiftModifier and hasattr(self._input, "combo"):
                self._input.combo(["SHIFT", special])
            else:
                self._input.special_key(special)
            event.accept()
            return

        text = event.text()
        if text and text.isprintable():
            self._input.type_text(text)
            event.accept()
            return

        super().keyPressEvent(event)

    # ---- key helpers ----------------------------------------------------
    @staticmethod
    def _modifier_names(modifiers) -> list[str]:
        names: list[str] = []
        if modifiers & Qt.ControlModifier:
            names.append("CTRL")
        if modifiers & Qt.ShiftModifier:
            names.append("SHIFT")
        if modifiers & Qt.AltModifier:
            names.append("ALT")
        if modifiers & Qt.MetaModifier:
            names.append("GUI")
        return names

    @staticmethod
    def _key_token(event) -> str | None:
        key = event.key()
        if key in _SPECIAL_KEYS:
            return _SPECIAL_KEYS[key]
        if Qt.Key_A <= key <= Qt.Key_Z:
            return chr(ord("A") + key - Qt.Key_A)
        if Qt.Key_0 <= key <= Qt.Key_9:
            return chr(ord("0") + key - Qt.Key_0)
        text = event.text()
        if text and len(text) == 1 and text.isprintable():
            return text
        return None
