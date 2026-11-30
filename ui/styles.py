"""Paleta y tipografía nativas. Sin HTML, CSS ni motor web."""

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QLabel


BG = "#10141c"
CARD = "#191f2b"
INPUT = "#111722"
LINE = "#2b3445"
TEXT = "#edf1f7"
MUTED = "#9ba8bb"
TEAL = "#73e3c6"
GOLD = "#f4cf75"
ERROR = "#ff929b"


def font(size: int = 13, bold: bool = False) -> QFont:
    result = QFont("Segoe UI")
    result.setPixelSize(size)
    result.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    return result


def text_color(widget, color: str, role=QPalette.ColorRole.WindowText) -> None:
    palette = widget.palette()
    palette.setColor(role, QColor(color))
    widget.setPalette(palette)


def label(text: str, size: int = 13, color: str = TEXT, bold: bool = False) -> QLabel:
    from PySide6.QtCore import Qt
    result = QLabel(text)
    result.setTextFormat(Qt.TextFormat.PlainText)
    result.setFont(font(size, bold))
    text_color(result, color)
    return result


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    palette = QPalette()
    for role, color in {
        QPalette.ColorRole.Window: BG,
        QPalette.ColorRole.WindowText: TEXT,
        QPalette.ColorRole.Base: INPUT,
        QPalette.ColorRole.AlternateBase: CARD,
        QPalette.ColorRole.Text: TEXT,
        QPalette.ColorRole.Button: CARD,
        QPalette.ColorRole.ButtonText: TEXT,
        QPalette.ColorRole.Highlight: TEAL,
        QPalette.ColorRole.HighlightedText: BG,
        QPalette.ColorRole.ToolTipBase: CARD,
        QPalette.ColorRole.ToolTipText: TEXT,
        QPalette.ColorRole.PlaceholderText: "#68778c",
        QPalette.ColorRole.Mid: LINE,
        QPalette.ColorRole.Dark: BG,
        QPalette.ColorRole.Light: LINE,
    }.items():
        palette.setColor(role, QColor(color))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(MUTED))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(MUTED))
    app.setPalette(palette)
    app.setFont(font())
