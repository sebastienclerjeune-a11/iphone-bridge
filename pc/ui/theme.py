"""iPhoneBridge visual identity.

Black and wine-red, soft cards, generous spacing. The theme is original: it
takes the *idea* of a modern dark desktop app, not any resource or code from
another product.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication


class Palette:
    bg = "#08080A"
    sidebar = "#0C0C10"
    surface = "#121218"
    surface_alt = "#17171E"
    surface_hi = "#1D1D25"
    border = "#25252E"
    border_hi = "#343440"
    text = "#F5F1F3"
    muted = "#A1969D"
    faint = "#6F656C"
    wine = "#8C2341"
    wine_hi = "#B3325A"
    crimson = "#D24C6B"
    ok = "#3FBE92"
    warn = "#E3A64B"
    danger = "#E15C6C"
    info = "#6EA8E8"


PILL_COLORS = {
    "idle": ("#15151B", "#2A2A34", Palette.muted),
    "busy": ("#241C12", "#4A3A20", Palette.warn),
    "ok": ("#10211B", "#234A3C", Palette.ok),
    "error": ("#261318", "#4C2730", Palette.danger),
}

QSS = f"""
* {{
    outline: none;
}}

QWidget {{
    background: transparent;
    color: {Palette.text};
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}}

QMainWindow, QDialog {{
    background: {Palette.bg};
}}

QFrame#Sidebar {{
    background: {Palette.sidebar};
    border: none;
    border-right: 1px solid #1C1C24;
}}

QFrame#TopBar {{
    background: {Palette.bg};
    border: none;
    border-bottom: 1px solid #1A1A21;
}}

QFrame#Hero {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #171017, stop:0.55 #121218, stop:1 #0E0E13);
    border: 1px solid #33202A;
    border-radius: 18px;
}}

QFrame#Card {{
    background: {Palette.surface};
    border: 1px solid {Palette.border};
    border-radius: 16px;
}}

QFrame#Card[accent="true"] {{
    border: 1px solid #3B2230;
}}

QFrame#Inset {{
    background: #0D0D12;
    border: 1px solid #22222B;
    border-radius: 12px;
}}

QFrame#Divider {{
    background: {Palette.border};
    border: none;
    max-height: 1px;
    min-height: 1px;
}}

QLabel {{
    background: transparent;
}}

QLabel#PageTitle {{
    font-size: 26px;
    font-weight: 700;
    color: {Palette.text};
}}

QLabel#PageSubtitle {{
    font-size: 12px;
    color: {Palette.muted};
}}

QLabel#CardTitle {{
    font-size: 15px;
    font-weight: 600;
    color: {Palette.text};
}}

QLabel#CardHint {{
    font-size: 11px;
    color: #8B8188;
}}

QLabel#MetricValue {{
    font-size: 24px;
    font-weight: 700;
    color: #FFFFFF;
}}

QLabel#MetricCaption {{
    font-size: 10px;
    font-weight: 600;
    color: #8B8188;
}}

QLabel#Value {{
    font-size: 13px;
    font-weight: 600;
    color: {Palette.text};
}}

QLabel#Muted {{
    color: {Palette.muted};
}}

QLabel#Faint {{
    color: {Palette.faint};
    font-size: 11px;
}}

QLabel#SectionLabel {{
    color: #91878E;
    font-size: 11px;
    font-weight: 600;
}}

QLabel#LogoTitle {{
    font-size: 16px;
    font-weight: 700;
    color: {Palette.text};
}}

QLabel#LogoSub {{
    font-size: 10px;
    color: #8B8188;
}}

QLabel#Badge {{
    background: #241821;
    border: 1px solid #4A2A3A;
    border-radius: 8px;
    padding: 4px 9px;
    color: #E6A9B8;
    font-size: 10px;
    font-weight: 600;
}}

QLabel#BadgeOk {{
    background: #10211B;
    border: 1px solid #234A3C;
    border-radius: 8px;
    padding: 4px 9px;
    color: {Palette.ok};
    font-size: 10px;
    font-weight: 600;
}}

QPushButton {{
    background: #1A1A22;
    border: 1px solid #2C2C37;
    border-radius: 9px;
    padding: 8px 14px;
    color: #EDE8EB;
    font-weight: 500;
    min-height: 18px;
}}

QPushButton:hover {{
    background: #20202A;
    border-color: #3A3A48;
}}

QPushButton:pressed {{
    background: #14141A;
}}

QPushButton:disabled {{
    color: #655E64;
    background: #111116;
    border-color: #22222B;
}}

QPushButton[kind="primary"] {{
    background: {Palette.wine};
    border: 1px solid #A62C4F;
    color: #FFFFFF;
    font-weight: 600;
}}

QPushButton[kind="primary"]:hover {{
    background: #A62C4F;
    border-color: #C13A60;
}}

QPushButton[kind="primary"]:pressed {{
    background: #731C36;
}}

QPushButton[kind="primary"]:disabled {{
    background: #2A1720;
    border-color: #3A2430;
    color: #8B7079;
}}

QPushButton[kind="danger"] {{
    background: transparent;
    border: 1px solid #5A2A33;
    color: #E58A96;
}}

QPushButton[kind="danger"]:hover {{
    background: #241318;
    border-color: #7A3642;
}}

QPushButton[kind="ghost"] {{
    background: transparent;
    border: none;
    color: {Palette.muted};
    padding: 6px 8px;
}}

QPushButton[kind="ghost"]:hover {{
    background: #1A1A22;
    color: {Palette.text};
}}

QPushButton[kind="ghost"]:disabled {{
    background: transparent;
    color: #514A50;
}}

QPushButton#NavButton {{
    background: transparent;
    border: none;
    border-left: 3px solid transparent;
    border-radius: 0px;
    text-align: left;
    padding: 10px 12px 10px 13px;
    color: {Palette.muted};
    font-weight: 500;
}}

QPushButton#NavButton:hover {{
    background: #131319;
    color: {Palette.text};
}}

QPushButton#NavButton:checked {{
    background: #17121A;
    color: #FFFFFF;
    border-left: 3px solid {Palette.wine_hi};
}}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: #0D0D12;
    border: 1px solid #2A2A34;
    border-radius: 9px;
    padding: 7px 10px;
    color: {Palette.text};
    selection-background-color: {Palette.wine};
    min-height: 20px;
}}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border-color: {Palette.wine_hi};
}}

QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled {{
    color: #655E64;
    background: #101015;
    border-color: #22222B;
}}

QComboBox {{
    padding-right: 24px;
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}

QComboBox QAbstractItemView {{
    background: #14141A;
    border: 1px solid #2C2C37;
    border-radius: 8px;
    padding: 4px;
    color: {Palette.text};
    selection-background-color: {Palette.wine};
    selection-color: #FFFFFF;
}}

QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
    background: #17171E;
    border: 1px solid #2A2A34;
    width: 18px;
}}

QCheckBox {{
    spacing: 8px;
    color: #E7E1E4;
}}

QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid #3A3A46;
    background: #0D0D12;
}}

QCheckBox::indicator:hover {{
    border-color: {Palette.wine_hi};
}}

QCheckBox::indicator:checked {{
    background: {Palette.wine};
    border-color: {Palette.wine_hi};
}}

QSlider::groove:horizontal {{
    height: 4px;
    background: #26262F;
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background: {Palette.wine};
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    width: 16px;
    height: 16px;
    margin: -7px 0;
    border-radius: 9px;
    background: {Palette.crimson};
    border: 2px solid {Palette.bg};
}}

QScrollArea {{
    border: none;
    background: transparent;
}}

QScrollArea > QWidget > QWidget {{
    background: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}

QScrollBar::handle:vertical {{
    background: #2E2E38;
    border-radius: 5px;
    min-height: 28px;
}}

QScrollBar::handle:vertical:hover {{
    background: #3C3C49;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
    border: none;
    height: 0px;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px;
}}

QScrollBar::handle:horizontal {{
    background: #2E2E38;
    border-radius: 5px;
    min-width: 28px;
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: none;
    border: none;
    width: 0px;
}}

QPlainTextEdit {{
    background: #0B0B0F;
    border: 1px solid #22222B;
    border-radius: 12px;
    padding: 10px;
    color: #C9C1C6;
    selection-background-color: {Palette.wine};
}}

QMenuBar {{
    background: transparent;
    color: {Palette.muted};
    padding: 2px 8px;
}}

QMenuBar::item {{
    background: transparent;
    padding: 5px 10px;
    border-radius: 6px;
}}

QMenuBar::item:selected {{
    background: #1A1A22;
    color: {Palette.text};
}}

QMenu {{
    background: #14141A;
    border: 1px solid #2C2C37;
    border-radius: 10px;
    padding: 6px;
}}

QMenu::item {{
    padding: 7px 26px 7px 14px;
    border-radius: 6px;
}}

QMenu::item:selected {{
    background: {Palette.wine};
    color: #FFFFFF;
}}

QMenu::separator {{
    height: 1px;
    background: #2A2A34;
    margin: 6px 8px;
}}

QStatusBar {{
    background: #0A0A0D;
    border-top: 1px solid #1C1C24;
    color: #8B8188;
}}

QStatusBar::item {{
    border: none;
}}

QToolTip {{
    background: #17171E;
    color: {Palette.text};
    border: 1px solid #343440;
    border-radius: 6px;
    padding: 6px 8px;
}}

QSplitter::handle {{
    background: {Palette.border};
}}
"""


def _pick_font() -> QFont:
    families = set(QFontDatabase.families())
    for candidate in ("Segoe UI Variable Text", "Segoe UI", "Inter"):
        if candidate in families:
            return QFont(candidate, 10)
    return QFont("Sans Serif", 10)


def _build_palette() -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(Palette.bg))
    palette.setColor(QPalette.WindowText, QColor(Palette.text))
    palette.setColor(QPalette.Base, QColor("#0D0D12"))
    palette.setColor(QPalette.AlternateBase, QColor(Palette.surface))
    palette.setColor(QPalette.Text, QColor(Palette.text))
    palette.setColor(QPalette.Button, QColor(Palette.surface))
    palette.setColor(QPalette.ButtonText, QColor(Palette.text))
    palette.setColor(QPalette.BrightText, QColor("#FFFFFF"))
    palette.setColor(QPalette.Highlight, QColor(Palette.wine_hi))
    palette.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ToolTipBase, QColor(Palette.surface_alt))
    palette.setColor(QPalette.ToolTipText, QColor(Palette.text))
    palette.setColor(QPalette.PlaceholderText, QColor(Palette.faint))
    palette.setColor(QPalette.Link, QColor(Palette.crimson))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        palette.setColor(QPalette.Disabled, role, QColor(Palette.faint))
    return palette


def apply_theme(app: QApplication) -> None:
    """Apply the iPhoneBridge look to the whole application."""
    app.setStyle("Fusion")
    app.setPalette(_build_palette())
    app.setFont(_pick_font())
    app.setStyleSheet(QSS)
