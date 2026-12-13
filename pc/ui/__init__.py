"""iPhoneBridge desktop presentation layer.

The package contains only widgets, painting and page composition. All real
work (USB, Wi-Fi security, decoding, input) stays in the ``pc`` modules.
"""

from .icons import LogoMark, logo_icon, logo_pixmap, make_icon, make_pixmap
from .pages import (
    ConnectionPage,
    ControlsPage,
    DiagnosticsWorker,
    DisplayPage,
    HomePage,
    PerformancePage,
    SettingsPage,
    VideoPage,
)
from .theme import PILL_COLORS, Palette, apply_theme
from .widgets import (
    Card,
    Divider,
    Field,
    InfoRow,
    MetricCard,
    NavButton,
    Notice,
    PreviewSurface,
    Sparkline,
    StatusDot,
    StatusLine,
    StatusPill,
    SummaryCard,
    make_button,
)

__all__ = [
    "Card",
    "ConnectionPage",
    "ControlsPage",
    "DiagnosticsWorker",
    "DisplayPage",
    "Divider",
    "Field",
    "HomePage",
    "InfoRow",
    "LogoMark",
    "MetricCard",
    "NavButton",
    "Notice",
    "PILL_COLORS",
    "Palette",
    "PerformancePage",
    "PreviewSurface",
    "SettingsPage",
    "Sparkline",
    "StatusDot",
    "StatusLine",
    "StatusPill",
    "SummaryCard",
    "VideoPage",
    "apply_theme",
    "logo_icon",
    "logo_pixmap",
    "make_button",
    "make_icon",
    "make_pixmap",
]
